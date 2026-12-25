use rust_system_lab::boot::*;
const WINDOW:MemoryWindow=MemoryWindow{base:0x1000,length:0x1000};
fn image()->Vec<u8>{fixture(0x1000,0x1000,b"0123456789abcdef").unwrap()}
fn fix_header(data:&mut[u8]){
    let crc=crc32(&data[..28]);data[28..32].copy_from_slice(&crc.to_le_bytes());
}
#[test]
fn known_crc_and_valid_payload(){
    assert_eq!(crc32(b"123456789"),0xcbf43926);
    assert_eq!(crc32(b""),0);
    let bytes=image();let parsed=parse(&bytes,WINDOW).unwrap();
    assert_eq!((parsed.load,parsed.entry),(0x1000,0x1000));
    assert_eq!(parsed.payload,b"0123456789abcdef");
    assert_eq!(parsed.payload.as_ptr(),bytes[32..].as_ptr());
}
#[test]
fn every_single_bit_corruption_is_rejected(){
    let good=image();
    for bit in 0..good.len()*8{
        let mut bad=good.clone();bad[bit/8]^=1<<(bit%8);
        assert!(parse(&bad,WINDOW).is_err(),"corrupt bit {bit} accepted");
    }
}
#[test]
fn truncated_and_extra_bytes(){
    let good=image();
    for n in 0..good.len(){assert!(parse(&good[..n],WINDOW).is_err());}
    let mut bad=good.clone();bad.push(0);
    assert_eq!(parse(&bad,WINDOW),Err(BootError::Length));
}
#[test]
fn internally_consistent_but_invalid_header(){
    let mut b=image();b[5]=1;fix_header(&mut b);
    assert_eq!(parse(&b,WINDOW),Err(BootError::Reserved));
    let mut b=image();b[4]=2;fix_header(&mut b);
    assert_eq!(parse(&b,WINDOW),Err(BootError::Version));
    let mut b=image();b[16..20].copy_from_slice(&u32::MAX.to_le_bytes());fix_header(&mut b);
    assert_eq!(parse(&b,WINDOW),Err(BootError::Length));
}
#[test]
fn window_and_entry_contracts(){
    for(load,entry,payload,error)in [
        (0xffc,0x1000,&[0_u8;8][..],BootError::LoadOutsideWindow),
        (0x1ffc,0x1ffc,&[0_u8;8][..],BootError::LoadOutsideWindow),
        (0x1000,0x1010,&[0_u8;16][..],BootError::EntryOutsideImage),
        (0x1000,0x1001,&[0_u8;16][..],BootError::EntryAlignment),
        (0x1000,0x1000,&[][..],BootError::Empty),
    ]{assert_eq!(parse(&fixture(load,entry,payload).unwrap(),WINDOW),Err(error));}
    assert_eq!(parse(&image(),MemoryWindow{base:u64::MAX,length:1}),Err(BootError::AddressOverflow));
}
#[test]
fn valid_last_byte_and_32bit_wrap(){
    let end=MemoryWindow{base:0xffff_fff0,length:16};
    assert!(parse(&fixture(0xffff_fffc,0xffff_fffc,&[0;4]).unwrap(),end).is_ok());
    let wide=MemoryWindow{base:0xffff_fff0,length:32};
    assert_eq!(parse(&fixture(0xffff_fffc,0xffff_fffc,&[0;5]).unwrap(),wide),Err(BootError::LoadOutsideWindow));
}
