#![no_std]
//! Pure address-dependent pattern model used by host and firmware checks.
pub fn pattern(index:usize, inverse:bool)->u32 {
    let base=(index as u32).wrapping_mul(0x9e37_79b9)^0xa5a5_5a5a;
    if inverse{!base}else{base}
}
pub fn first_mismatch(words:&[u32],inverse:bool)->Option<usize>{
    words.iter().enumerate().find_map(|(i,&w)|(w!=pattern(i,inverse)).then_some(i))
}
#[cfg(test)]
mod tests{
    use super::*;
    #[test]
    fn known_patterns_and_inverse(){
        assert_eq!(pattern(0,false),0xa5a55a5a);
        assert_eq!(pattern(0,true),0x5a5aa5a5);
        for i in 0..32 {assert_eq!(pattern(i,false)^pattern(i,true),u32::MAX);}
    }
    #[test]
    fn first_corruption_and_empty(){
        let mut words=core::array::from_fn::<_,32,_>(|i|pattern(i,false));
        assert_eq!(first_mismatch(&words,false),None);
        words[7]^=1;words[12]^=2;
        assert_eq!(first_mismatch(&words,false),Some(7));
        assert_eq!(first_mismatch(&[],false),None);
    }
    #[test]
    fn all_single_bit_mutants(){
        let original=core::array::from_fn::<_,32,_>(|i|pattern(i,true));
        for i in 0..32 {for bit in 0..32 {
            let mut words=original;words[i]^=1<<bit;
            assert_eq!(first_mismatch(&words,true),Some(i));
        }}
    }
}
