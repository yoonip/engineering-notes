use rust_binary_inspection::pcie::*;
fn put16(b:&mut[u8],i:usize,v:u16){b[i..i+2].copy_from_slice(&v.to_le_bytes());}
fn put32(b:&mut[u8],i:usize,v:u32){b[i..i+4].copy_from_slice(&v.to_le_bytes());}
fn dump()->Vec<u8>{
    let mut b=vec![0;4096];put16(&mut b,0,0x1234);put16(&mut b,2,0x5678);
    put16(&mut b,4,6);put16(&mut b,6,0x10);put32(&mut b,8,0x02000001);
    put32(&mut b,0x10,0x8000000c);put32(&mut b,0x14,1);put32(&mut b,0x18,0x2001);
    b[0x34]=0x40;b[0x40]=0x10;b[0x41]=0x60;put16(&mut b,0x42,2);
    put32(&mut b,0x4c,4|(8<<4));put16(&mut b,0x52,3|(4<<4));
    b[0x60]=5;b[0x61]=0;
    put32(&mut b,0x100,1|(2<<16)|(0x140<<20));put32(&mut b,0x140,3|(1<<16));
    b
}
#[test]
fn type0_bars_and_link(){let s=parse(&dump()).unwrap();assert_eq!(s.vendor,0x1234);assert_eq!(s.bars,vec![Bar::Mem64{slot:0,address:0x180000000,prefetch:true},Bar::Io{slot:2,address:0x2000}]);assert_eq!(s.link,Some(Link{speed_code:3,width:4,max_speed_code:4,max_width:8}));assert_eq!(s.caps,Some(vec![(0x10,0x40),(5,0x60)]));}
#[test]
fn aer_and_extended_chain(){let s=parse(&dump()).unwrap();assert_eq!(s.ext_caps,Some(vec![(1,2,0x100),(3,1,0x140)]));assert_eq!(s.aer.unwrap().correctable,0);}
#[test]
fn malformed_capability_pointers_and_loops(){let mut b=dump();b[0x61]=0x40;assert_eq!(parse(&b),Err(Error::Cycle));let mut b=dump();b[0x34]=0x41;assert_eq!(parse(&b),Err(Error::Pointer));let mut b=dump();b[0x34]=0xfc;b[0xfc]=0x10;put16(&mut b,0xfe,2);assert_eq!(parse(&b),Err(Error::Truncated));}
#[test]
fn malformed_extended_chain(){let mut b=dump();put32(&mut b,0x140,3|(1<<16)|(0x100<<20));assert_eq!(parse(&b),Err(Error::Cycle));let mut b=dump();put32(&mut b,0x100,1|(2<<16)|(0x142<<20));assert_eq!(parse(&b),Err(Error::Pointer));let mut b=dump();put32(&mut b,0x140,u32::MAX);assert_eq!(parse(&b),Err(Error::Capability));}
#[test]
fn incomplete_is_not_pass(){let b=dump();let full=parse(&b).unwrap();let short=parse(&b[..256]).unwrap();assert!(short.ext_caps.is_none());assert_eq!(compare(&full,&short).status,Status::Incomplete);let short=parse(&b[..64]).unwrap();assert!(short.caps.is_none());assert_eq!(compare(&full,&short).status,Status::Incomplete);}
#[test]
fn stable_and_link_regression(){let b=dump();let before=parse(&b).unwrap();assert_eq!(compare(&before,&before).status,Status::Pass);let mut a=b.clone();put16(&mut a,0x52,2|(2<<4));let c=compare(&before,&parse(&a).unwrap());assert_eq!(c.status,Status::Fail);assert_eq!(c.failures,vec!["link speed regressed","link width regressed"]);}
#[test]
fn sticky_aer_and_masks(){let mut a=dump();put32(&mut a,0x110,1);let before=parse(&a).unwrap();put32(&mut a,0x110,0x41);put32(&mut a,0x114,0x40);let c=compare(&before,&parse(&a).unwrap());assert_eq!(c.new_correctable,0x40);assert_eq!(c.status,Status::Fail);assert!(c.missing.contains(&"AER reporting policy changed"));assert_eq!(compare(&before,&before).new_correctable,0);}
#[test]
fn missing_or_invalid_identity_and_bars(){let mut b=dump();put16(&mut b,0,0xffff);assert_eq!(parse(&b),Err(Error::Absent));let mut b=dump();b[0x0e]=1;assert_eq!(parse(&b),Err(Error::HeaderType));let mut b=dump();put32(&mut b,0x24,4);assert_eq!(parse(&b),Err(Error::BarType));}
#[test]
fn invalid_link_observation_and_identity_change(){let b=dump();let before=parse(&b).unwrap();let mut a=b.clone();put16(&mut a,0x52,0);assert_eq!(compare(&before,&parse(&a).unwrap()).status,Status::Incomplete);put16(&mut a,2,0x9999);assert_eq!(compare(&before,&parse(&a).unwrap()).status,Status::Fail);}
