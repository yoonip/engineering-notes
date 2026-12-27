use rust_link_margin_lab::{ber,grid::{Grid,AxisSpan}};
use std::{fs::File,io::{BufReader,Read},process::ExitCode};
fn parse<T:std::str::FromStr>(s:&str)->Result<T,String>{s.parse().map_err(|_|"invalid number".into())}
fn axis(s:&str)->Result<Vec<i32>,String>{s.split(',').map(parse).collect()}
fn span(name:&str,value:Option<AxisSpan>){
    if let Some(s)=value{println!("AXIS {name} low={} high={} low_stop={} high_stop={}",s.low,s.high,s.low_stop.label(),s.high_stop.label());}
    else{println!("AXIS {name} UNAVAILABLE");}
}
fn run(args:&[String])->Result<(),String>{
    match args{
        [cmd,n,k,alpha,target]if cmd=="ber"=>{
            let r=ber::classify(parse(n)?,parse(k)?,true,parse(alpha)?,parse(target)?).map_err(|e|format!("{e:?}"))?;
            println!("STATUS {}",r.status.label());
            if let Some(v)=r.observed{println!("OBSERVED {v:.16e}");}
            if let Some(v)=r.upper{println!("UPPER {v:.16e}");}
            Ok(())
        }
        [cmd,xs,ys,cx,cy,alpha,target,csv]if cmd=="grid"=>{
            // Limit the actual file input before allocating CSV line buffers.
            let mut data=Vec::new();
            File::open(csv).map_err(|e|e.to_string())?.take(1024*1024+1).read_to_end(&mut data).map_err(|e|e.to_string())?;
            if data.len()>1024*1024{return Err("CSV too large".into());}
            let g=Grid::from_csv(axis(xs)?,axis(ys)?,BufReader::new(&data[..]),parse(alpha)?,parse(target)?).map_err(|e|format!("{e:?}"))?;
            let r=g.analyze(parse(cx)?,parse(cy)?).map_err(|e|format!("{e:?}"))?;
            println!("CENTER {}",r.center.label());
            println!("COUNTS pass={} fail={} insufficient={} unlock={} missing={}",r.cells[0],r.cells[1],r.cells[2],r.cells[3],r.cells[4]);
            println!("CONNECTED_PASS {}",r.connected_pass);
            span("phase_mui",r.phase);span("threshold_mv",r.threshold);
            Ok(())
        }
        _=>Err("usage: ber BITS ERRORS ALPHA TARGET | grid PHASE_CSV THRESHOLD_CSV CENTER_PHASE CENTER_THRESHOLD ALPHA TARGET FILE".into()),
    }
}
fn main()->ExitCode{match run(&std::env::args().skip(1).collect::<Vec<_>>()){
    Ok(())=>ExitCode::SUCCESS,Err(e)=>{eprintln!("ERROR {e}");ExitCode::from(2)}
}}
