//! Strict, read-only snapshots of PCI type-0 endpoints.
//! No BAR sizing writes, no sysfs access, no link retraining.
use crate::{le16,le32};

#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Error { Length, Absent, HeaderType, Pointer, Cycle, Capability, Truncated, BarType, Duplicate }
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Bar {
    Io{slot:u8,address:u32},
    Mem32{slot:u8,address:u32,prefetch:bool},
    Mem64{slot:u8,address:u64,prefetch:bool},
}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct Link{pub speed_code:u8,pub width:u8,pub max_speed_code:u8,pub max_width:u8}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct Aer{pub uncorrectable:u32,pub uncorrectable_mask:u32,pub severity:u32,pub correctable:u32,pub correctable_mask:u32}
#[derive(Debug,Clone,PartialEq,Eq)]
pub struct Snapshot{
    pub vendor:u16,pub device:u16,pub class:u32,pub command:u16,
    pub bars:Vec<Bar>,pub caps:Option<Vec<(u8,usize)>>,
    pub ext_caps:Option<Vec<(u16,u8,usize)>>,pub link:Option<Link>,pub aer:Option<Aer>,
}
fn w(data:&[u8],off:usize)->Result<u16,Error>{le16(data,off).ok_or(Error::Truncated)}
fn d(data:&[u8],off:usize)->Result<u32,Error>{le32(data,off).ok_or(Error::Truncated)}

pub fn parse(data:&[u8])->Result<Snapshot,Error>{
    if !matches!(data.len(),64|256|4096){return Err(Error::Length);}
    let vendor=w(data,0)?;if vendor==0xffff||vendor==0{return Err(Error::Absent);}
    if data[0x0e]&0x7f!=0{return Err(Error::HeaderType);}
    let mut bars=Vec::new();
    let mut slot=0_u8;
    while slot<6{
        let off=0x10+usize::from(slot)*4;
        let raw=d(data,off)?;
        // All-zero BAR can mean unassigned OR unimplemented; don't guess size.
        if raw==0{slot+=1;continue;}
        if raw&1!=0{bars.push(Bar::Io{slot,address:raw&!3});}
        else{
            let prefetch=raw&8!=0;
            match(raw>>1)&3{
                0=>bars.push(Bar::Mem32{slot,address:raw&!15,prefetch}),
                2=>{
                    if slot==5{return Err(Error::BarType);}
                    let address=(u64::from(d(data,off+4)?)<<32)|u64::from(raw&!15);
                    bars.push(Bar::Mem64{slot,address,prefetch});slot+=1;
                }
                _=>return Err(Error::BarType), // intentionally excludes legacy below-1MiB BAR
            }
        }
        slot+=1;
    }

    // Conventional capability list uses byte offsets inside the first 256 bytes.
    let mut link=None;
    let caps=if data.len()<256{None}else{
        let mut entries=Vec::new();
        if w(data,6)?&0x10!=0{
            let mut ptr=usize::from(data[0x34]);
            let mut seen=[false;256];
            while ptr!=0{
                if !(0x40..=0xfc).contains(&ptr)||ptr&3!=0{return Err(Error::Pointer);}
                if seen[ptr]{return Err(Error::Cycle);}seen[ptr]=true;
                let id=data[ptr];let next=usize::from(data[ptr+1]);
                if id==0xff{return Err(Error::Capability);}
                if id==0x10{
                    if entries.iter().any(|(id,_)|*id==0x10){return Err(Error::Duplicate);}
                    if ptr+4>256{return Err(Error::Truncated);}
                    let flags=w(data,ptr+2)?;
                    let version=flags&15;let port_type=(flags>>4)&15;
                    if version==0{return Err(Error::Capability);}
                    // Only endpoint and legacy endpoint link fields are interpreted.
                    // RC-integrated endpoint and other types remain unobserved.
                    if matches!(port_type,0|1){
                        if ptr+0x14>256{return Err(Error::Truncated);}
                        let maximum=d(data,ptr+0x0c)?;let status=w(data,ptr+0x12)?;
                        link=Some(Link{speed_code:(status&15)as u8,width:((status>>4)&63)as u8,
                            max_speed_code:(maximum&15)as u8,max_width:((maximum>>4)&63)as u8});
                    }
                }
                entries.push((id,ptr));ptr=next;
            }
        }
        Some(entries)
    };

    // Extended capability headers are available only in a full 4 KiB snapshot.
    let mut aer=None;
    let ext_caps=if data.len()!=4096{None}else{
        let mut entries=Vec::new();let mut seen=[false;1024];let mut ptr=0x100_usize;
        loop{
            if !(0x100..=0xffc).contains(&ptr)||ptr&3!=0{return Err(Error::Pointer);}
            if seen[ptr/4]{return Err(Error::Cycle);}seen[ptr/4]=true;
            let raw=d(data,ptr)?;
            if raw==0 && ptr==0x100{break;}
            if raw==0 || raw==u32::MAX{return Err(Error::Capability);}
            let id=(raw&0xffff)as u16;let version=((raw>>16)&15)as u8;
            let next=(raw>>20)as usize; // raw low pointer bits checked, not silently masked
            if id==0||id==0xffff||version==0{return Err(Error::Capability);}
            if id==1{
                if aer.is_some(){return Err(Error::Duplicate);}
                if ptr+0x18>4096{return Err(Error::Truncated);}
                aer=Some(Aer{uncorrectable:d(data,ptr+4)?,uncorrectable_mask:d(data,ptr+8)?,
                    severity:d(data,ptr+0xc)?,correctable:d(data,ptr+0x10)?,correctable_mask:d(data,ptr+0x14)?});
            }
            entries.push((id,version,ptr));
            if next==0{break;}ptr=next;
        }
        Some(entries)
    };
    Ok(Snapshot{vendor,device:w(data,2)?,class:d(data,8)?>>8,command:w(data,4)?,bars,caps,ext_caps,link,aer})
}

#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Status{Pass,Fail,Incomplete}
#[derive(Debug,PartialEq,Eq)]
pub struct Comparison{pub status:Status,pub failures:Vec<&'static str>,pub missing:Vec<&'static str>,
    pub new_uncorrectable:u32,pub new_correctable:u32}

/// Conservative example policy, not PCI-SIG certification.
/// Require same identity, no speed/width regression, no newly asserted AER
/// status bits. AER status is sticky; these are NOT event counters.
/// Compare raw status, including masked bits, to avoid hiding observations.
pub fn compare(before:&Snapshot,after:&Snapshot)->Comparison{
    let mut failures=Vec::new();let mut missing=Vec::new();
    if (before.vendor,before.device,before.class)!=(after.vendor,after.device,after.class){failures.push("identity changed");}
    let valid=|l:Link| (1..=7).contains(&l.speed_code) && (1..=7).contains(&l.max_speed_code)
        && matches!(l.width,1|2|4|8|12|16|32)
        && matches!(l.max_width,1|2|4|8|12|16|32)
        && l.speed_code<=l.max_speed_code && l.width<=l.max_width;
    match(before.link,after.link){
        (Some(a),Some(b)) if valid(a)&&valid(b)=>{
            if b.speed_code<a.speed_code{failures.push("link speed regressed");}
            if b.width<a.width{failures.push("link width regressed");}
        }
        _=>missing.push("usable link status missing"),
    }
    let(mut u,mut c)=(0,0);
    match(before.aer,after.aer){
        (Some(a),Some(b))=>{
            u=b.uncorrectable&!a.uncorrectable;c=b.correctable&!a.correctable;
            if u!=0{failures.push("new uncorrectable AER status");}
            if c!=0{failures.push("new correctable AER status");}
            if (a.uncorrectable_mask,a.correctable_mask,a.severity)!=(b.uncorrectable_mask,b.correctable_mask,b.severity){
                missing.push("AER reporting policy changed");
            }
        }
        _=>missing.push("AER snapshot missing"),
    }
    let status=if !failures.is_empty(){Status::Fail}else if !missing.is_empty(){Status::Incomplete}else{Status::Pass};
    Comparison{status,failures,missing,new_uncorrectable:u,new_correctable:c}
}
