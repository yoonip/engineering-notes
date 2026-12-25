//! A pure byte-comparison model for a validation tool.
//! It reports length mismatch separately from byte-value mismatch.
#[derive(Debug,PartialEq,Eq)]
pub enum Verdict { Pass, LengthMismatch, Mismatch{index:usize} }

/// Compare the exact length and contents of two byte slices.
///
/// ```
/// use rust_curriculum::public_api::{compare,Verdict};
/// assert_eq!(compare(&[1,2],&[1,2]),Verdict::Pass);
/// assert_eq!(compare(&[1],&[2]),Verdict::Mismatch{index:0});
/// ```
pub fn compare(expected:&[u8],observed:&[u8])->Verdict{
    if expected.len()!=observed.len(){return Verdict::LengthMismatch;}
    match expected.iter().zip(observed).position(|(a,b)|a!=b){
        Some(index)=>Verdict::Mismatch{index},
        None=>Verdict::Pass,
    }
}
