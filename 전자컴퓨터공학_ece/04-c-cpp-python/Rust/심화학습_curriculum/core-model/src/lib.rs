#![no_std]

pub fn xor_checksum(data:&[u8])->u8{data.iter().fold(0,|a,&b|a^b)}
pub fn adc_to_mv(raw:u16)->Option<u32>{
    if raw>4095{return None;}
    Some(u32::from(raw)*3300/4095)
}
