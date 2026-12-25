#![no_std]
//! Pure frame and copy checks, shared by host unit tests and the emulated firmware.

#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum FrameError { Short,Length,Crc }

/// CRC-16/CCITT-FALSE: poly 0x1021, init 0xffff, no reflection, xorout 0.
pub fn crc16(data:&[u8])->u16{
    let mut crc=0xffff_u16;
    for &byte in data {
        crc^=u16::from(byte)<<8;
        for _ in 0..8 {
            crc=if crc&0x8000!=0{(crc<<1)^0x1021}else{crc<<1};
        }
    }
    crc
}

/// Frame: u8 payload length, payload, little-endian CRC16 of payload.
pub fn parse_frame(data:&[u8])->Result<&[u8],FrameError>{
    if data.len()<3{return Err(FrameError::Short);}
    let n=usize::from(data[0]);
    if data.len()!=n+3{return Err(FrameError::Length);}
    let payload=&data[1..1+n];
    let actual=u16::from_le_bytes([data[1+n],data[2+n]]);
    if crc16(payload)!=actual{return Err(FrameError::Crc);}
    Ok(payload)
}

pub fn copy_checked(source:&[u8],destination:&mut[u8])->bool{
    if source.len()!=destination.len(){return false;}
    destination.copy_from_slice(source);
    source==destination
}
pub fn integrity(expected:&[u8],observed:&[u8])->bool{expected==observed}

#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn known_crc(){assert_eq!(crc16(b"123456789"),0x29b1);assert_eq!(crc16(b""),0xffff);}
    #[test]
    fn frame_and_single_bit_corruptions(){
        // CRC-16/CCITT-FALSE of 123456789 is 0x29b1.
        let original=*b"\x09123456789\xb1\x29";
        assert_eq!(parse_frame(&original),Ok(&b"123456789"[..]));
        for i in 0..original.len()*8{
            let mut frame=original;frame[i/8]^=1<<(i%8);
            assert!(parse_frame(&frame).is_err());
        }
    }
    #[test]
    fn copy_length_and_fault(){
        let source=[0x55,0xaa,0,255];
        let mut dest=[0;4];
        assert!(copy_checked(&source,&mut dest));assert!(integrity(&source,&dest));
        dest[2]^=1;assert!(!integrity(&source,&dest));
        assert!(!copy_checked(&source,&mut[0;3]));
    }
}
