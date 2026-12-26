use rust_evidence_verifier::{audit,read_manifest,Plan,Results,Overall};
use std::{path::Path,process::ExitCode};
fn run(args:&[String])->Result<u8,String>{
    let [plan,results,root]=args else{return Err("usage: rust_evidence_verifier PLAN.json RESULTS.json EVIDENCE_ROOT".into());};
    let p:Plan=read_manifest(Path::new(plan)).map_err(|e|format!("{e:?}"))?;
    let r:Results=read_manifest(Path::new(results)).map_err(|e|format!("{e:?}"))?;
    let report=audit(&p,&r,Path::new(root)).map_err(|e|format!("{e:?}"))?;
    println!("{}",serde_json::to_string_pretty(&report).map_err(|e|e.to_string())?);
    Ok(match report.status{Overall::Pass=>0,Overall::Fail=>1,Overall::Incomplete=>2})
}
fn main()->ExitCode{match run(&std::env::args().skip(1).collect::<Vec<_>>()){
    Ok(code)=>ExitCode::from(code),Err(e)=>{eprintln!("INVALID {e}");ExitCode::from(3)}
}}
