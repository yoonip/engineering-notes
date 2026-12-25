//! Device-specific reference semantics layered on a protocol-correct trace.
//! A successful B response commits the masked write. R compares the current word.
//! Concurrent read/write responses at the same address are rejected as ambiguous.

use crate::axi::{Event,WriteData};
use std::collections::BTreeMap;

#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct Register {pub address:u32,pub reset:u32,pub writable_mask:u32}
#[derive(Debug,Clone,Copy)]
struct Word {value:u32,writable:u32}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Error {
    Config,Ambiguous,InvalidStrobe,
    WriteResponse{address:u32,expected:u8,observed:u8},
    ReadResponse{address:u32,expected:u8,observed:u8},
    ReadValue{address:u32,expected:u32,observed:u32},
}
#[derive(Debug,Clone)]
pub struct Scoreboard {words:BTreeMap<u32,Word>}

pub fn byte_mask(strobe:u8)->Result<u32,Error>{
    if strobe>15{return Err(Error::InvalidStrobe);}
    let mut mask=0;
    for lane in 0..4{
        if strobe&(1<<lane)!=0{mask|=0xff_u32<<(lane*8);}
    }
    Ok(mask)
}
impl Scoreboard {
    pub fn new(registers:&[Register])->Result<Self,Error>{
        let mut words=BTreeMap::new();
        if registers.is_empty(){return Err(Error::Config);}
        for r in registers{
            if r.address&3!=0||words.insert(r.address,Word{value:r.reset,writable:r.writable_mask}).is_some(){
                return Err(Error::Config);
            }
        }
        Ok(Self{words})
    }
    pub fn value(&self,address:u32)->Option<u32>{self.words.get(&address).map(|w|w.value)}
    /// Compare one cycle's completed responses. The whole batch is atomic to this model.
    pub fn observe(&mut self,events:&[Event])->Result<(),Error>{
        let mut next=self.clone();
        for w in events{
            if let Event::WriteResponse{address,..}=w {
                if events.iter().any(|r|matches!(r,Event::ReadResponse{address:a,..} if a==address)){
                    return Err(Error::Ambiguous);
                }
            }
        }
        for event in events{
            match *event{
                Event::WriteResponse{address,data,response}=>next.write(address,data,response)?,
                Event::ReadResponse{address,data}=>{
                    let word=next.value(address);
                    let expected=if word.is_some(){0}else{3};
                    if data.response!=expected{
                        return Err(Error::ReadResponse{address,expected,observed:data.response});
                    }
                    if let Some(value)=word {
                        if data.value!=value {
                            return Err(Error::ReadValue{address,expected:value,observed:data.value});
                        }
                    }
                }
            }
        }
        *self=next;
        Ok(())
    }
    fn write(&mut self,address:u32,data:WriteData,response:u8)->Result<(),Error>{
        let expected=if self.words.contains_key(&address){0}else{3};
        if response!=expected{return Err(Error::WriteResponse{address,expected,observed:response});}
        if let Some(word)=self.words.get_mut(&address){
            let mask=byte_mask(data.strobe)?&word.writable;
            // Only byte-enabled, writable bits are modified.
            word.value=(word.value&!mask)|(data.value&mask);
        }
        Ok(())
    }
}

pub const MAP_HEADER:&str="address,reset,writable_mask";
pub fn parse_map(text:&str)->Result<Vec<Register>,&'static str>{
    let mut lines=text.lines();
    if lines.next()!=Some(MAP_HEADER){return Err("invalid register map header");}
    let mut out=Vec::new();
    for line in lines{
        let mut cols=line.split(',');
        let mut value=||cols.next().ok_or("missing map column")?.parse::<u32>().map_err(|_|"invalid map value");
        let r=Register{address:value()?,reset:value()?,writable_mask:value()?};
        if cols.next().is_some(){return Err("extra map column");}
        out.push(r);
    }
    if out.is_empty(){return Err("empty register map");}
    Ok(out)
}
