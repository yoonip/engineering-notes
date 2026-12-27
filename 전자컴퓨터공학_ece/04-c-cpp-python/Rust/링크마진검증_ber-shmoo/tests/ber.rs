use rust_link_margin_lab::ber::*;
#[test]
fn zero_errors_are_not_zero_probability(){
    let p=upper_bound(3_000_000_000_000,0,0.05).unwrap();
    assert!((p-9.98577424517498e-13).abs()<1e-23);
    assert_eq!(classify(3_000_000_000_000,0,true,0.05,1e-12).unwrap().status,Status::Qualified);
    assert_eq!(classify(1_000_000_000_000,0,true,0.05,1e-12).unwrap().status,Status::Insufficient);
}
#[test]
fn nonzero_errors_and_probability_boundary(){
    // For n=2,k=1: CDF=1-p^2, so p_U=sqrt(1-alpha).
    assert!((upper_bound(2,1,0.05).unwrap()-0.95_f64.sqrt()).abs()<1e-13);
    assert_eq!(upper_bound(1,1,0.05),Ok(1.0));
    assert_eq!(classify(100,2,true,0.05,0.01).unwrap().status,Status::ObservedFailure);
    assert_eq!(classify(10_000_000_000_000,1,true,0.05,1e-12).unwrap().status,Status::Qualified);
}
#[test]
fn monotonicity_in_trials_and_errors(){
    for k in 0..=10{
        let a=upper_bound(100,k,0.05).unwrap();
        let b=upper_bound(200,k,0.05).unwrap();
        assert!(b<a);
        if k>0{assert!(a>upper_bound(100,k-1,0.05).unwrap());}
    }
}
#[test]
fn invalid_missing_and_unlock_are_distinct(){
    assert_eq!(upper_bound(0,0,0.05),Err(Error::Counts));
    assert_eq!(upper_bound(MAX_BITS+1,0,0.05),Err(Error::Counts));
    assert_eq!(upper_bound(3,4,0.05),Err(Error::Counts));
    assert_eq!(upper_bound(10,0,f64::NAN),Err(Error::Confidence));
    assert_eq!(classify(1,0,true,0.05,0.0).unwrap_err(),Error::Target);
    assert_eq!(classify(0,0,true,0.05,1e-12).unwrap().status,Status::Insufficient);
    let u=classify(100,0,false,0.05,1e-12).unwrap();
    assert_eq!(u.status,Status::Unlock);assert!(u.observed.is_none()&&u.upper.is_none());
}
#[test]
fn bounded_nonzero_solver_does_not_claim_pass_without_bound(){
    assert_eq!(upper_bound(1000,257,0.05),Err(Error::TooManyErrors));
    let r=classify(1_000_000_000_000,257,true,0.05,1e-6).unwrap();
    assert_eq!(r.status,Status::Insufficient);assert!(r.upper.is_none());
}
