use rust_binary_inspection::elf::*;
fn put16(b:&mut[u8],i:usize,v:u16){b[i..i+2].copy_from_slice(&v.to_le_bytes());}
fn put32(b:&mut[u8],i:usize,v:u32){b[i..i+4].copy_from_slice(&v.to_le_bytes());}
fn put64(b:&mut[u8],i:usize,v:u64){b[i..i+8].copy_from_slice(&v.to_le_bytes());}
fn image64()->Vec<u8>{
    let mut b=vec![0;0x200];b[..7].copy_from_slice(b"\x7fELF\x02\x01\x01");
    put16(&mut b,16,2);put16(&mut b,18,62);put32(&mut b,20,1);
    put64(&mut b,24,0x400100);put64(&mut b,32,64);
    put16(&mut b,52,64);put16(&mut b,54,56);put16(&mut b,56,1);
    let p=64;put32(&mut b,p,1);put32(&mut b,p+4,5);
    put64(&mut b,p+8,0x100);put64(&mut b,p+16,0x400100);put64(&mut b,p+24,0x400100);
    put64(&mut b,p+32,16);put64(&mut b,p+40,32);put64(&mut b,p+48,0x100);
    b
}
fn arm32()->Vec<u8>{
    let mut b=vec![0;0x100];b[..7].copy_from_slice(b"\x7fELF\x01\x01\x01");
    put16(&mut b,16,2);put16(&mut b,18,40);put32(&mut b,20,1);
    put32(&mut b,24,0x1001);put32(&mut b,28,52);
    put16(&mut b,40,52);put16(&mut b,42,32);put16(&mut b,44,1);
    let p=52;put32(&mut b,p,1);put32(&mut b,p+4,0x80);put32(&mut b,p+8,0x1000);
    put32(&mut b,p+12,0x1000);put32(&mut b,p+16,16);put32(&mut b,p+20,16);
    put32(&mut b,p+24,5);put32(&mut b,p+28,0x80);b
}
#[test]
fn elf64_file_memory_and_entry(){let img=parse(&image64()).unwrap();assert_eq!(img.class,Class::Elf64);assert_eq!(img.loads[0].memsz-img.loads[0].filesz,16);assert_eq!(img.check_entry(),Ok(()));}
#[test]
fn arm_thumb_entry_and_wrong_arch(){let mut b=arm32();put32(&mut b,68,1);put32(&mut b,72,1);assert_eq!(parse(&b).unwrap().check_entry(),Ok(()));put16(&mut b,18,3);assert_eq!(parse(&b).unwrap().check_entry(),Err(Error::EntryNotExecutable));}
#[test]
fn truncated_header_or_table(){let b=image64();for n in 0..120{assert!(parse(&b[..n]).is_err(),"length {n}");}}
#[test]
fn malformed_sizes_and_overflow(){let mut b=image64();put64(&mut b,96,33);assert_eq!(parse(&b),Err(Error::FileLargerThanMemory));let mut b=image64();put64(&mut b,72,u64::MAX);assert_eq!(parse(&b),Err(Error::FileRange));let mut b=image64();put64(&mut b,80,u64::MAX-15);assert_eq!(parse(&b),Err(Error::MemoryRange));}
#[test]
fn entry_in_zero_fill_or_nonexecute(){let mut b=image64();put64(&mut b,24,0x400110);assert_eq!(parse(&b).unwrap().check_entry(),Err(Error::EntryNotExecutable));let mut b=image64();put32(&mut b,68,6);assert_eq!(parse(&b).unwrap().check_entry(),Err(Error::EntryNotExecutable));}
#[test]
fn alignment_and_extended_count(){let mut b=image64();put64(&mut b,112,3);assert_eq!(parse(&b),Err(Error::Alignment));let mut b=image64();put64(&mut b,80,0x400101);assert_eq!(parse(&b),Err(Error::Alignment));let mut b=image64();put16(&mut b,56,65535);assert_eq!(parse(&b),Err(Error::UnsupportedCount));}
#[test]
fn elf32_exclusive_end_and_endian(){let mut b=arm32();put32(&mut b,60,0xffff_ff80);put32(&mut b,68,16);put32(&mut b,72,128);assert!(parse(&b).is_ok());put32(&mut b,72,129);assert_eq!(parse(&b),Err(Error::MemoryRange));b[5]=2;assert_eq!(parse(&b),Err(Error::Endian));}
