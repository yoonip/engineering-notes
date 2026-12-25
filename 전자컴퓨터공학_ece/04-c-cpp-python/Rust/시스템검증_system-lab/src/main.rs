use rust_system_lab::{axi,boot,scoreboard};
use std::{fs::File,io::{BufRead,BufReader,Read},process::ExitCode};

const MAX_IMAGE: u64 = 16*1024*1024;
const MAX_CSV_LINE:usize=1024;

fn number(text:&str)->Result<u64,String>{
    if let Some(hex)=text.strip_prefix("0x") {
        u64::from_str_radix(hex,16).map_err(|e|e.to_string())
    } else { text.parse::<u64>().map_err(|e|e.to_string()) }
}

fn read_limited(path:&str,max:u64)->Result<Vec<u8>,String>{
    let file=File::open(path).map_err(|e|e.to_string())?;
    let mut data=Vec::new();
    file.take(max+1).read_to_end(&mut data).map_err(|e|e.to_string())?;
    if data.len() as u64>max {return Err("input exceeds size limit".into());}
    Ok(data)
}

fn check_axi(path:&str,depth:usize,mut scoreboard:Option<scoreboard::Scoreboard>)->Result<(),String>{
    let file=File::open(path).map_err(|e|e.to_string())?;
    let mut reader=BufReader::new(file);
    let mut buffer=Vec::new();
    let mut line=0_u64;
    let mut monitor=axi::Monitor::new(depth);
    loop {
        buffer.clear();
        // Limit allocation per trace line even for untrusted input.
        let n=reader.by_ref().take((MAX_CSV_LINE+1) as u64)
            .read_until(b'\n',&mut buffer).map_err(|e|e.to_string())?;
        if n==0 {break;}
        line=line.checked_add(1).ok_or("line counter overflow")?;
        if n>MAX_CSV_LINE {return Err(format!("line {line}: too long"));}
        let text=std::str::from_utf8(&buffer).map_err(|e|e.to_string())?.trim_end_matches(['\r','\n']);
        if line==1 {
            if text!=axi::CSV_HEADER {return Err("invalid CSV header".into());}
            continue;
        }
        let cycle=axi::parse_csv_line(text).map_err(|e|format!("line {line}: {e}"))?;
        let events=monitor.observe(cycle).map_err(|e|format!("line {line}: {e:?}"))?;
        if let Some(score)=scoreboard.as_mut(){score.observe(&events).map_err(|e|format!("line {line}: {e:?}"))?;}
    }
    if line<2 {return Err("trace has no sampled cycles".into());}
    monitor.finish().map_err(|e|format!("end of trace: {e:?}"))?;
    let mode=if scoreboard.is_some(){"AXI_SCORE"}else{"AXI"};
    println!("PASS {mode} cycles={} responses={}",line-1,monitor.completed());
    Ok(())
}
fn run(args:&[String])->Result<(),String>{
    match args {
        [command,path,base,size] if command=="boot-check"=>{
            let bytes=read_limited(path,MAX_IMAGE)?;
            let window=boot::MemoryWindow {base:number(base)?,length:number(size)?};
            let image=boot::parse(&bytes,window).map_err(|e|format!("{e:?}"))?;
            println!("PASS BOOT load=0x{:x} entry=0x{:x} bytes={}",image.load,image.entry,image.payload.len());
            Ok(())
        }
        [command,path,depth] if command=="axi-check"=>{
            let depth=usize::try_from(number(depth)?).map_err(|_|"invalid depth")?;
            if !(1..=1024).contains(&depth){return Err("depth must be 1..=1024".into());}
            check_axi(path,depth,None)
        }
        [command,path,depth,map] if command=="axi-score"=>{
            let depth=usize::try_from(number(depth)?).map_err(|_|"invalid depth")?;
            if !(1..=1024).contains(&depth){return Err("depth must be 1..=1024".into());}
            let map_bytes=read_limited(map,64*1024)?;
            let registers=scoreboard::parse_map(std::str::from_utf8(&map_bytes).map_err(|e|e.to_string())?)?;
            let score=scoreboard::Scoreboard::new(&registers).map_err(|e|format!("{e:?}"))?;
            check_axi(path,depth,Some(score))
        }
        _=>Err("usage: rust_system_lab boot-check FILE BASE SIZE | axi-check CSV DEPTH | axi-score CSV DEPTH MAP".into()),
    }
}
fn main()->ExitCode{
    match run(&std::env::args().skip(1).collect::<Vec<_>>()) {
        Ok(())=>ExitCode::SUCCESS,
        Err(e)=>{eprintln!("FAIL {e}");ExitCode::FAILURE}
    }
}
