use rust_system_lab::{axi::CSV_HEADER,boot::fixture};
use std::{fs,path::PathBuf,process::Command,sync::atomic::{AtomicU64,Ordering}};
static NEXT:AtomicU64=AtomicU64::new(0);
struct Temp(PathBuf);
impl Temp{
    fn new()->Self{
        let p=std::env::temp_dir().join(format!("rust-system-lab-{}-{}",std::process::id(),NEXT.fetch_add(1,Ordering::Relaxed)));
        fs::create_dir(&p).unwrap();Self(p)
    }
    fn write(&self,name:&str,data:impl AsRef<[u8]>)->PathBuf{
        let p=self.0.join(name);fs::write(&p,data).unwrap();p
    }
}
impl Drop for Temp{fn drop(&mut self){let _=fs::remove_dir_all(&self.0);}}
fn run(args:&[&str])->std::process::Output{
    Command::new(env!("CARGO_BIN_EXE_rust_system_lab")).args(args).output().unwrap()
}
#[test]
fn actual_boot_cli_pass_and_payload_corruption(){
    let t=Temp::new();let bytes=fixture(0x1000,0x1000,b"test").unwrap();let p=t.write("image.bin",&bytes);
    let out=run(&["boot-check",p.to_str().unwrap(),"0x1000","0x1000"]);
    assert!(out.status.success());assert!(String::from_utf8_lossy(&out.stdout).contains("PASS BOOT"));
    let mut bad=bytes;bad[32]^=1;let p=t.write("bad.bin",bad);
    let out=run(&["boot-check",p.to_str().unwrap(),"0x1000","0x1000"]);
    assert!(!out.status.success());assert!(String::from_utf8_lossy(&out.stderr).contains("PayloadCrc"));
}
#[test]
fn actual_axi_cli_and_dropped_valid(){
    let t=Temp::new();
    let p=t.write("good.csv",format!("{CSV_HEADER}\n1,1,4,1,1,7,15,0,0,0,0,0,0,0,0,0,0\n0,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0\n"));
    let out=run(&["axi-check",p.to_str().unwrap(),"2"]);
    assert!(out.status.success(),"{}",String::from_utf8_lossy(&out.stderr));
    assert!(String::from_utf8_lossy(&out.stdout).contains("cycles=2 responses=1"));
    let p=t.write("bad.csv",format!("{CSV_HEADER}\n1,0,4,0,0,0,0,0,0,0,0,0,0,0,0,0,0\n0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0\n"));
    let out=run(&["axi-check",p.to_str().unwrap(),"2"]);
    assert!(!out.status.success());assert!(String::from_utf8_lossy(&out.stderr).contains("ValidDropped"));
}
#[test]
fn actual_cli_rejects_missing_and_oversize_line(){
    let t=Temp::new();let p=t.write("header.csv",format!("{CSV_HEADER}\n"));
    assert!(!run(&["axi-check",p.to_str().unwrap(),"1"]).status.success());
    let p=t.write("long.csv",format!("{CSV_HEADER}\n{}\n","0".repeat(2000)));
    let out=run(&["axi-check",p.to_str().unwrap(),"1"]);
    assert!(!out.status.success());assert!(String::from_utf8_lossy(&out.stderr).contains("too long"));
    assert!(!run(&["unknown"]).status.success());
}

#[test]
fn protocol_pass_does_not_imply_data_correctness(){
    let t=Temp::new();let trace=t.write("data.csv",format!("{CSV_HEADER}\n0,0,0,0,0,0,0,0,0,0,1,1,8,0,0,0,0\n0,0,0,0,0,0,0,0,0,0,0,0,0,1,1,43,0\n"));
    let map=t.write("map.csv","address,reset,writable_mask\n8,42,0\n");
    let p=trace.to_str().unwrap();let m=map.to_str().unwrap();
    assert!(run(&["axi-check",p,"2"]).status.success());
    let out=run(&["axi-score",p,"2",m]);
    assert!(!out.status.success());assert!(String::from_utf8_lossy(&out.stderr).contains("ReadValue"));
}
#[test]
fn scoreboard_cli_passes_correct_trace(){
    let t=Temp::new();
    let trace=t.write("trace.csv",include_str!("../fixtures/axi_good.csv"));
    let map=t.write("map.csv",include_str!("../fixtures/register_map.csv"));
    let out=run(&["axi-score",trace.to_str().unwrap(),"2",map.to_str().unwrap()]);
    assert!(out.status.success(),"{}",String::from_utf8_lossy(&out.stderr));
    assert!(String::from_utf8_lossy(&out.stdout).contains("PASS AXI_SCORE"));
}
