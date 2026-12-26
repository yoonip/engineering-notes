use rust_binary_inspection::{elf,pcie};
use std::{fs::File,io::Read,process::ExitCode};
const MAX_ELF:u64=64*1024*1024;
fn read(path:&str,max:u64)->Result<Vec<u8>,String>{
    let mut bytes=Vec::new();File::open(path).map_err(|e|e.to_string())?.take(max+1).read_to_end(&mut bytes).map_err(|e|e.to_string())?;
    if bytes.len() as u64>max{return Err("input exceeds limit".into());}Ok(bytes)
}
fn pcie_file(path:&str)->Result<pcie::Snapshot,String>{
    pcie::parse(&read(path,4096)?).map_err(|e|format!("{e:?}"))
}
fn run(args:&[String])->Result<u8,String>{
    match args{
        [cmd,path] if cmd=="elf-check"=>{
            let data=read(path,MAX_ELF)?;
            let image=elf::parse(&data).map_err(|e|format!("{e:?}"))?;
            image.check_entry().map_err(|e|format!("{e:?}"))?;
            println!("ELF class={:?} machine={} entry=0x{:x} loads={}",image.class,image.machine,image.entry,image.loads.len());
            for s in image.loads{println!("LOAD {:x} {:x} {:x} {:x} {:x} {:x} {:x}",s.offset,s.vaddr,s.paddr,s.filesz,s.memsz,s.flags,s.align);}
            Ok(0)
        }
        [cmd,path] if cmd=="pcie-inspect"=>{
            let s=pcie_file(path)?;
            println!("PCI {:04x}:{:04x} class={:06x} command={:04x}",s.vendor,s.device,s.class,s.command);
            for b in s.bars{println!("BAR {b:?}");}
            println!("CAPS {:?}",s.caps);println!("EXT_CAPS {:?}",s.ext_caps);
            println!("LINK {:?}",s.link);println!("AER {:?}",s.aer);Ok(0)
        }
        [cmd,before,after] if cmd=="pcie-compare"=>{
            let result=pcie::compare(&pcie_file(before)?,&pcie_file(after)?);
            println!("STATUS {:?}",result.status);
            println!("NEW_AER uncorrectable=0x{:08x} correctable=0x{:08x}",result.new_uncorrectable,result.new_correctable);
            for reason in result.failures{println!("FAIL {reason}");}
            for reason in result.missing{println!("INCOMPLETE {reason}");}
            Ok(match result.status{pcie::Status::Pass=>0,pcie::Status::Fail=>1,pcie::Status::Incomplete=>2})
        }
        _=>Err("usage: elf-check FILE | pcie-inspect DUMP | pcie-compare BEFORE AFTER".into())
    }
}
fn main()->ExitCode{match run(&std::env::args().skip(1).collect::<Vec<_>>()){
    Ok(code)=>ExitCode::from(code),Err(e)=>{eprintln!("ERROR {e}");ExitCode::from(3)}
}}
