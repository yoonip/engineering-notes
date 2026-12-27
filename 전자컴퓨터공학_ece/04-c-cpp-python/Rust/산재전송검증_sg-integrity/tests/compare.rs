use rust_sg_integrity::compare::*;
use std::io::{self,Read};
struct Short<'a>{data:&'a[u8],max:usize,interrupt:bool}
impl Read for Short<'_>{
    fn read(&mut self,b:&mut[u8])->io::Result<usize>{
        if self.interrupt{self.interrupt=false;return Err(io::ErrorKind::Interrupted.into());}
        let n=b.len().min(self.max).min(self.data.len());b[..n].copy_from_slice(&self.data[..n]);self.data=&self.data[n..];Ok(n)
    }
}
#[test]
fn short_reads_and_eintr_are_not_mismatches(){
    let a=vec![42;CHUNK+17];
    let r=compare(Short{data:&a,max:3,interrupt:true},Short{data:&a,max:19,interrupt:true},4).unwrap();
    assert!(r.matches());assert_eq!(r.compared_bytes,a.len() as u64);
}
#[test]
fn exact_offsets_across_buffer_boundaries(){
    let a=vec![0;CHUNK+3];let mut b=a.clone();b[CHUNK-1]=0x81;b[CHUNK]=0x04;b[CHUNK+2]=0xff;
    let r=compare(&a[..],&b[..],2).unwrap();
    assert_eq!(r.mismatched_bytes,3);assert_eq!(r.differing_bits,11);
    assert_eq!(r.examples.iter().map(|m|m.offset).collect::<Vec<_>>(),vec![(CHUNK-1) as u64,CHUNK as u64]);
    assert_eq!(r.lane_bit_errors,[2,1,2,1,1,1,1,2]);
}
#[test]
fn length_mismatch_and_empty(){
    let r=compare(&b"abc"[..],&b"abcd"[..],4).unwrap();assert!(!r.matches());assert_eq!(r.mismatched_bytes,0);
    assert_eq!((r.expected_bytes,r.actual_bytes,r.compared_bytes),(3,4,3));
    let r=compare(&b""[..],&b""[..],0).unwrap();assert!(r.matches());
}
#[test]
fn exhaustive_byte_pair_reference(){
    let a=(0_u32..65536).map(|x|(x>>8)as u8).collect::<Vec<_>>();
    let b=(0_u32..65536).map(|x|x as u8).collect::<Vec<_>>();
    let r=compare(&a[..],&b[..],0).unwrap();
    assert_eq!(r.mismatched_bytes,65280);assert_eq!(r.differing_bits,262144);
    assert_eq!(r.lane_bit_errors,[32768;8]);assert!(r.examples.is_empty());
}
#[test]
fn read_error_not_eof(){
    struct Broken;
    impl Read for Broken{fn read(&mut self,_:&mut[u8])->io::Result<usize>{Err(io::Error::other("injected read error"))}}
    assert!(compare(Broken,&b""[..],0).is_err());
    assert!(compare(&b""[..],&b""[..],MAX_EXAMPLES+1).is_err());
}
