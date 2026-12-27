use rust_sg_integrity::{sg::{self,Policy,Segment},compare};
use std::{fs::File,process::ExitCode};
fn number(s:&str)->Result<u64,String>{
    if let Some(h)=s.strip_prefix("0x"){u64::from_str_radix(h,16).map_err(|e|e.to_string())}
    else{s.parse::<u64>().map_err(|e|e.to_string())}
}
fn run(args:&[String])->Result<u8,String>{
    match args{
        [cmd,a,b] if cmd=="compare"=>{
            let r=compare::compare(File::open(a).map_err(|e|e.to_string())?,File::open(b).map_err(|e|e.to_string())?,8).map_err(|e|e.to_string())?;
            println!("STATUS {}",if r.matches(){"PASS"}else{"FAIL"});
            println!("BYTES expected={} actual={} compared={}",r.expected_bytes,r.actual_bytes,r.compared_bytes);
            println!("ERRORS bytes={} bits={}",r.mismatched_bytes,r.differing_bits);
            println!("LANES {:?}",r.lane_bit_errors);
            for m in &r.examples{println!("MISMATCH offset=0x{:x} expected=0x{:02x} actual=0x{:02x}",m.offset,m.expected,m.actual);}
            Ok(u8::from(!r.matches()))
        }
        [cmd,max,boundary,alignment,mask,limit,segments @ ..] if cmd=="plan"=>{
            let policy=Policy{max_bytes:u32::try_from(number(max)?).map_err(|_|"max too large")?,boundary:number(boundary)?,
                alignment:number(alignment)?,dma_mask:number(mask)?,max_descriptors:usize::try_from(number(limit)?).map_err(|_|"limit too large")?};
            let input=segments.iter().map(|s|{let(a,b)=s.split_once(':').ok_or("use address:length")?;
                Ok(Segment{address:number(a)?,len:number(b)?})}).collect::<Result<Vec<_>,String>>()?;
            let plan=sg::plan(&input,policy).map_err(|e|format!("{e:?}"))?;
            sg::verify(&input,policy,&plan).map_err(|e|format!("internal verification: {e:?}"))?;
            for d in &plan{println!("DESC 0x{:x} {} {}",d.dma_address,d.len,d.logical_offset);}
            println!("PLAN_PASS descriptors={}",plan.len());
            Ok(0)
        }
        _=>Err("usage: compare EXPECTED ACTUAL | plan MAX BOUNDARY ALIGN MASK LIMIT ADDRESS:LENGTH ...".into()),
    }
}
fn main()->ExitCode{match run(&std::env::args().skip(1).collect::<Vec<_>>()){
    Ok(n)=>ExitCode::from(n),Err(e)=>{eprintln!("ERROR {e}");ExitCode::from(2)}
}}
