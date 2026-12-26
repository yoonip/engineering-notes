#![no_std]
//! Register-value calculations, independent of actual hardware clocks.
pub const ENABLE:u32=1;
pub const TICKINT:u32=2;
pub const CLKSOURCE:u32=4;
pub fn reload(ticks:u32)->Option<u32>{
    if (1..=0x0100_0000).contains(&ticks){Some(ticks-1)}else{None}
}
pub fn control(interrupt:bool)->u32{ENABLE|CLKSOURCE|if interrupt{TICKINT}else{0}}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn twenty_four_bit_reload_contract(){
        assert_eq!(reload(1),Some(0));
        assert_eq!(reload(1024),Some(1023));
        assert_eq!(reload(0x0100_0000),Some(0x00ff_ffff));
        assert_eq!(reload(0),None);assert_eq!(reload(0x0100_0001),None);
    }
    #[test]
    fn interrupt_enable_is_independent_of_counter_enable(){
        assert_eq!(control(true),7);assert_eq!(control(false),5);
    }
}
