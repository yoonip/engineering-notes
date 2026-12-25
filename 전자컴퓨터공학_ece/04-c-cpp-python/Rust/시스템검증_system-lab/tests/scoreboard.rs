use rust_system_lab::{axi::{Event,ReadData,WriteData},scoreboard::*};
fn w(a:u32,v:u32,s:u8,r:u8)->Event{Event::WriteResponse{address:a,data:WriteData{value:v,strobe:s},response:r}}
fn r(a:u32,v:u32,s:u8)->Event{Event::ReadResponse{address:a,data:ReadData{value:v,response:s}}}
fn model()->Scoreboard{Scoreboard::new(&[
    Register{address:4,reset:0xa5a5_5a5a,writable_mask:0x00ff_ffff},
    Register{address:8,reset:42,writable_mask:0},
]).unwrap()}
#[test]
fn strobe_and_register_policy(){
    let mut m=model();
    m.observe(&[w(4,0x1122_3344,0b0101,0)]).unwrap();
    // byte lanes 0 and 2 change, high reserved byte remains unchanged.
    assert_eq!(m.value(4),Some(0xa522_5a44));
    m.observe(&[r(4,0xa522_5a44,0),w(8,u32::MAX,15,0)]).unwrap();
    assert_eq!(m.value(8),Some(42));
}
#[test]
fn all_byte_strobe_masks_against_independent_bit_model(){
    for strobe in 0_u8..16{
        let expected=(0..32).filter(|i|strobe&(1<<(i/8))!=0).fold(0_u32,|m,i|m|(1_u32<<i));
        assert_eq!(byte_mask(strobe),Ok(expected));
    }
    assert_eq!(byte_mask(16),Err(Error::InvalidStrobe));
}
#[test]
fn valid_protocol_can_have_wrong_read_data(){
    let mut m=model();
    assert_eq!(m.observe(&[r(8,43,0)]),Err(Error::ReadValue{address:8,expected:42,observed:43}));
    assert_eq!(m.value(8),Some(42));
    m.observe(&[r(8,42,0)]).unwrap();
}
#[test]
fn decode_errors_and_response_mismatch(){
    let mut m=model();
    m.observe(&[w(12,1,15,3),r(12,0xdead_beef,3)]).unwrap_err(); // same-address ambiguity
    m.observe(&[w(12,1,15,3)]).unwrap();
    m.observe(&[r(12,0xdead_beef,3)]).unwrap();
    assert_eq!(m.observe(&[r(12,0,0)]),Err(Error::ReadResponse{address:12,expected:3,observed:0}));
    assert_eq!(m.observe(&[w(4,1,15,2)]),Err(Error::WriteResponse{address:4,expected:0,observed:2}));
}
#[test]
fn ambiguous_order_and_transactional_rollback(){
    let mut m=model();let before=m.value(4);
    assert_eq!(m.observe(&[w(4,1,15,0),r(4,1,0)]),Err(Error::Ambiguous));
    assert_eq!(m.observe(&[w(4,1,15,0),r(8,0,0)]),Err(Error::ReadValue{address:8,expected:42,observed:0}));
    assert_eq!(m.value(4),before);
}
#[test]
fn strict_register_map(){
    assert!(Scoreboard::new(&[]).is_err());
    assert!(Scoreboard::new(&[Register{address:1,reset:0,writable_mask:0}]).is_err());
    let input="address,reset,writable_mask\n4,0,15\n4,0,0\n";
    assert!(Scoreboard::new(&parse_map(input).unwrap()).is_err());
    assert!(parse_map("address,reset,writable_mask\n4,0\n").is_err());
}
