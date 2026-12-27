//! One-sided binomial upper confidence limits (Clopper-Pearson).
//! Independent Bernoulli trials with a constant error probability are assumed.
pub const MAX_BITS:u64=(1_u64<<53)-1; // exact integer conversion to f64
pub const MAX_ERRORS:u64=256; // bounded numerical work
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Error{Counts,Confidence,Target,TooManyErrors}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum Status{Qualified,ObservedFailure,Insufficient,Unlock}
impl Status{
    pub fn label(self)->&'static str{match self{
        Self::Qualified=>"PASS",Self::ObservedFailure=>"FAIL",
        Self::Insufficient=>"INSUFFICIENT",Self::Unlock=>"UNLOCK",
    }}
}
#[derive(Debug,Clone,Copy)]
pub struct Estimate{pub status:Status,pub observed:Option<f64>,pub upper:Option<f64>}
fn valid_alpha(alpha:f64)->bool{(1e-9..=0.5).contains(&alpha)}
fn valid_target(target:f64)->bool{target.is_finite()&&target>0.0&&target<1.0}

/// Log of a sum of two exponentials, without underflowing either term.
fn log_add(a:f64,b:f64)->f64{
    let hi=a.max(b);let lo=a.min(b);
    hi+(lo-hi).exp().ln_1p()
}
/// log P(X <= k) for a binomial random variable.
/// The recurrence uses P(X=i)/P(X=i-1) instead of factorials.
fn log_cdf(n:u64,k:u64,p:f64)->f64{
    if p==0.0||k==n{return 0.0;}
    if p==1.0{return f64::NEG_INFINITY;}
    let log_q=(-p).ln_1p();
    let log_ratio=p.ln()-log_q;
    let mut term=(n as f64)*log_q;
    let mut sum=term;
    for i in 1..=k{
        term+=((n-i+1)as f64).ln()-(i as f64).ln()+log_ratio;
        sum=log_add(sum,term);
    }
    sum.min(0.0)
}
/// Upper bound p_U solves P_pU(X<=k)=alpha, with p_U=1 if k=n.
/// The mathematical method is exact-binomial; floating evaluation is numerical.
pub fn upper_bound(n:u64,k:u64,alpha:f64)->Result<f64,Error>{
    if n==0||n>MAX_BITS||k>n{return Err(Error::Counts);}
    if !valid_alpha(alpha){return Err(Error::Confidence);}
    if k==n{return Ok(1.0);}
    if k==0{
        // 1 - alpha^(1/n), evaluated accurately for very small probabilities.
        return Ok(-(alpha.ln()/(n as f64)).exp_m1());
    }
    if k>MAX_ERRORS{return Err(Error::TooManyErrors);}
    let target=alpha.ln();
    let(mut lo,mut hi)=(0.0,1.0);
    // The CDF is nonincreasing in p. Keep its root bracketed.
    for _ in 0..100{
        let mid=lo+(hi-lo)/2.0;
        if mid==lo||mid==hi{break;}
        if log_cdf(n,k,mid)>target{lo=mid;}else{hi=mid;}
    }
    Ok(hi)
}
/// Example acceptance policy: observed ratio above target is a failure.
/// Qualification requires the numerical upper confidence limit below target.
/// An observed failure is not a hypothesis-test claim about the true BER.
pub fn classify(n:u64,k:u64,locked:bool,alpha:f64,target:f64)->Result<Estimate,Error>{
    if n>MAX_BITS||k>n{return Err(Error::Counts);}
    if !valid_alpha(alpha){return Err(Error::Confidence);}
    if !valid_target(target){return Err(Error::Target);}
    if !locked{return Ok(Estimate{status:Status::Unlock,observed:None,upper:None});}
    if n==0{return Ok(Estimate{status:Status::Insufficient,observed:None,upper:None});}
    let observed=k as f64/n as f64;
    let upper=match upper_bound(n,k,alpha){
        Ok(v)=>Some(v),Err(Error::TooManyErrors)=>None,Err(e)=>return Err(e),
    };
    // Numerical guard around the boundary; not interval-arithmetic proof.
    let status=if observed>target{Status::ObservedFailure}
        else if upper.is_some_and(|u|u<=target*(1.0-1e-10)){Status::Qualified}
        else{Status::Insufficient};
    Ok(Estimate{status,observed:Some(observed),upper})
}
