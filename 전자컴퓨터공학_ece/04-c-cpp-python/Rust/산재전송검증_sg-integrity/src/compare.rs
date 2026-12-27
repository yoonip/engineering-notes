//! Compare binary streams without assuming read() fills the requested buffer.
//! Bit-error counts refer only to paired bytes; unequal lengths are a separate failure.
use std::io::{self,Read};

pub const CHUNK:usize=64*1024;
pub const MAX_EXAMPLES:usize=1024;
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub struct Mismatch{pub offset:u64,pub expected:u8,pub actual:u8}
#[derive(Debug,PartialEq,Eq)]
pub struct Report{
    pub expected_bytes:u64,pub actual_bytes:u64,pub compared_bytes:u64,
    pub mismatched_bytes:u64,pub differing_bits:u128,pub lane_bit_errors:[u64;8],
    pub examples:Vec<Mismatch>,
}
impl Report{
    pub fn matches(&self)->bool{self.expected_bytes==self.actual_bytes&&self.mismatched_bytes==0}
}
fn fill(reader:&mut impl Read,buf:&mut[u8])->io::Result<usize>{
    let mut n=0;
    while n<buf.len(){
        match reader.read(&mut buf[n..]){
            Ok(0)=>break,
            Ok(k)=>n+=k,
            Err(e) if e.kind()==io::ErrorKind::Interrupted=>continue,
            Err(e)=>return Err(e),
        }
    }
    Ok(n)
}
fn add(a:u64,b:usize)->io::Result<u64>{
    a.checked_add(b as u64).ok_or_else(||io::Error::other("byte counter overflow"))
}
pub fn compare(mut expected:impl Read,mut actual:impl Read,limit:usize)->io::Result<Report>{
    if limit>MAX_EXAMPLES{return Err(io::Error::new(io::ErrorKind::InvalidInput,"example limit"));}
    let mut r=Report{expected_bytes:0,actual_bytes:0,compared_bytes:0,mismatched_bytes:0,
        differing_bits:0,lane_bit_errors:[0;8],examples:Vec::new()};
    let(mut a,mut b)=(vec![0;CHUNK],vec![0;CHUNK]);
    loop{
        let na=fill(&mut expected,&mut a)?;
        let nb=fill(&mut actual,&mut b)?;
        if na==0&&nb==0{break;}
        r.expected_bytes=add(r.expected_bytes,na)?;
        r.actual_bytes=add(r.actual_bytes,nb)?;
        let paired=na.min(nb);
        for i in 0..paired{
            let xor=a[i]^b[i];
            if xor!=0{
                r.mismatched_bytes=add(r.mismatched_bytes,1)?;
                r.differing_bits+=u128::from(xor.count_ones());
                for(bit,count)in r.lane_bit_errors.iter_mut().enumerate(){
                    if xor&(1<<bit)!=0{*count=add(*count,1)?;}
                }
                if r.examples.len()<limit{
                    r.examples.push(Mismatch{offset:add(r.compared_bytes,i)?,expected:a[i],actual:b[i]});
                }
            }
        }
        r.compared_bytes=add(r.compared_bytes,paired)?;
    }
    Ok(r)
}
