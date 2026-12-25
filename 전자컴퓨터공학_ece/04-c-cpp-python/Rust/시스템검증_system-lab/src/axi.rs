//! Single-ID AXI4-Lite logical trace checker.
//! AW/W and AR are independent request channels. B/R responses consume
//! previously accepted requests, not requests first accepted in that cycle.

use std::collections::VecDeque;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct WriteData { pub value:u32, pub strobe:u8 }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ReadData { pub value:u32, pub response:u8 }
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Channel<T> { pub valid:bool, pub ready:bool, pub payload:T }
impl<T:Default> Default for Channel<T> {
    fn default()->Self { Self {valid:false,ready:false,payload:T::default()} }
}
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Cycle {
    pub aw:Channel<u32>, pub w:Channel<(u32,u8)>, pub b:Channel<u8>,
    pub ar:Channel<u32>, pub r:Channel<(u32,u8)>,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Violation {
    ValidDropped(&'static str), PayloadChanged(&'static str),
    UnsolicitedB, UnsolicitedR, InvalidStrobe, InvalidResponse,
    Capacity(&'static str), Unfinished, CounterOverflow,
}
#[derive(Debug, Clone, Copy, Default)]
struct Hold<T>(Option<T>);
impl<T:Copy+PartialEq> Hold<T> {
    fn observe(&mut self,name:&'static str,c:Channel<T>)->Result<(),Violation> {
        if let Some(previous)=self.0 {
            if !c.valid { return Err(Violation::ValidDropped(name)); }
            if c.payload!=previous { return Err(Violation::PayloadChanged(name)); }
        }
        self.0=(c.valid&&!c.ready).then_some(c.payload);
        Ok(())
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Event {
    WriteResponse { address:u32, data:WriteData, response:u8 },
    ReadResponse { address:u32, data:ReadData },
}
#[derive(Debug, Clone)]
pub struct Monitor {
    depth:usize,
    aw_hold:Hold<u32>, w_hold:Hold<(u32,u8)>, b_hold:Hold<u8>,
    ar_hold:Hold<u32>, r_hold:Hold<(u32,u8)>,
    aw:VecDeque<u32>, w:VecDeque<WriteData>, writes:VecDeque<(u32,WriteData)>,
    reads:VecDeque<u32>,
    completed:u64,
}
fn accepted<T>(c:&Channel<T>)->bool { c.valid&&c.ready }

impl Monitor {
    pub fn new(depth:usize)->Self {
        Self { depth, aw_hold:Hold::default(),w_hold:Hold::default(),b_hold:Hold::default(),
            ar_hold:Hold::default(),r_hold:Hold::default(),aw:VecDeque::new(),w:VecDeque::new(),
            writes:VecDeque::new(),reads:VecDeque::new(),completed:0 }
    }
    pub fn completed(&self)->u64 { self.completed }

    /// Apply a cycle transactionally: a rejected cycle leaves all monitor state unchanged.
    pub fn observe(&mut self,c:Cycle)->Result<Vec<Event>,Violation> {
        let mut next=self.clone();
        let events=next.apply(c)?;
        *self=next;
        Ok(events)
    }
    fn apply(&mut self,c:Cycle)->Result<Vec<Event>,Violation> {
        self.aw_hold.observe("AW",c.aw)?; self.w_hold.observe("W",c.w)?;
        self.b_hold.observe("B",c.b)?; self.ar_hold.observe("AR",c.ar)?;
        self.r_hold.observe("R",c.r)?;
        if c.w.valid && c.w.payload.1 > 0x0f { return Err(Violation::InvalidStrobe); }
        // AXI4-Lite response encodings: OKAY=0, SLVERR=2, DECERR=3;
        // EXOKAY=1 is not supported by AXI4-Lite.
        if (c.b.valid && !matches!(c.b.payload,0|2|3))
            || (c.r.valid && !matches!(c.r.payload.1,0|2|3)) {
            return Err(Violation::InvalidResponse);
        }
        if c.b.valid && self.writes.is_empty() { return Err(Violation::UnsolicitedB); }
        if c.r.valid && self.reads.is_empty() { return Err(Violation::UnsolicitedR); }
        let mut events=Vec::new();
        if accepted(&c.b) {
            let (address,data)=self.writes.pop_front().ok_or(Violation::UnsolicitedB)?;
            events.push(Event::WriteResponse{address,data,response:c.b.payload});
        }
        if accepted(&c.r) {
            let address=self.reads.pop_front().ok_or(Violation::UnsolicitedR)?;
            events.push(Event::ReadResponse{address,data:ReadData{value:c.r.payload.0,response:c.r.payload.1}});
        }
        if accepted(&c.aw) { self.aw.push_back(c.aw.payload); }
        if accepted(&c.w) { self.w.push_back(WriteData{value:c.w.payload.0,strobe:c.w.payload.1}); }
        if accepted(&c.ar) { self.reads.push_back(c.ar.payload); }
        while !self.aw.is_empty() && !self.w.is_empty() {
            let address=self.aw.pop_front().expect("queue checked");
            let data=self.w.pop_front().expect("queue checked");
            self.writes.push_back((address,data));
        }
        for (name,len) in [("AW",self.aw.len()),("W",self.w.len()),("B",self.writes.len()),("R",self.reads.len())] {
            if len>self.depth { return Err(Violation::Capacity(name)); }
        }
        self.completed=self.completed.checked_add(events.len() as u64).ok_or(Violation::CounterOverflow)?;
        Ok(events)
    }
    pub fn finish(&self)->Result<(),Violation> {
        if !self.aw.is_empty()||!self.w.is_empty()||!self.writes.is_empty()||!self.reads.is_empty()
            ||self.aw_hold.0.is_some()||self.w_hold.0.is_some()||self.b_hold.0.is_some()
            ||self.ar_hold.0.is_some()||self.r_hold.0.is_some() {
            Err(Violation::Unfinished)
        } else { Ok(()) }
    }
}

/// A deliberately simple, strict CSV format (not a generic ILA exporter).
/// All 17 columns are mandatory decimal integers, except the first line header.
pub const CSV_HEADER:&str="aw_v,aw_r,aw_addr,w_v,w_r,w_data,w_strb,b_v,b_r,b_resp,ar_v,ar_r,ar_addr,r_v,r_r,r_data,r_resp";
pub fn parse_csv_line(line:&str)->Result<Cycle,&'static str> {
    let mut values=[0_u32;17];
    let mut iter=line.split(',');
    for v in &mut values {
        *v=iter.next().ok_or("missing column")?.parse().map_err(|_|"invalid integer")?;
    }
    if iter.next().is_some(){return Err("extra column");}
    let bit=|i:usize|match values[i]{0=>Ok(false),1=>Ok(true),_=>Err("invalid bit")};
    let narrow=|i:usize|u8::try_from(values[i]).map_err(|_|"field out of range");
    Ok(Cycle {
        aw:Channel{valid:bit(0)?,ready:bit(1)?,payload:values[2]},
        w:Channel{valid:bit(3)?,ready:bit(4)?,payload:(values[5],narrow(6)?)},
        b:Channel{valid:bit(7)?,ready:bit(8)?,payload:narrow(9)?},
        ar:Channel{valid:bit(10)?,ready:bit(11)?,payload:values[12]},
        r:Channel{valid:bit(13)?,ready:bit(14)?,payload:(values[15],narrow(16)?)},
    })
}
