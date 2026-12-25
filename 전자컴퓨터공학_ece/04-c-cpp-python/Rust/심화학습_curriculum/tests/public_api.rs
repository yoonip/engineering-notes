use rust_curriculum::public_api::{compare,Verdict};

#[test]
fn accepted_frames(){
    assert_eq!(compare(&[],&[]),Verdict::Pass);
    assert_eq!(compare(&[0,255],&[0,255]),Verdict::Pass);
}
#[test]
fn reject_length_and_value_mismatch(){
    assert_eq!(compare(&[1],&[1,2]),Verdict::LengthMismatch);
    assert_eq!(compare(&[1,2,3],&[1,9,8]),Verdict::Mismatch{index:1});
}
