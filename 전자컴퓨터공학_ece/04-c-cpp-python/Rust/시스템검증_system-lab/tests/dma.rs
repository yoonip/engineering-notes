use rust_system_lab::dma::*;
fn d(address:u64,length:u32)->Descriptor{Descriptor{address,length}}
fn ok(ticket:Ticket,bytes:u32)->Completion{Completion{ticket,bytes,success:true}}
fn q()->Queue{Queue::new(0x1000,0x1000,64,2).unwrap()}
#[test]
fn fifo_full_reclaim_and_reuse(){
    let mut q=q();let a=q.submit(d(0x1000,64)).unwrap();let b=q.submit(d(0x1040,64)).unwrap();
    assert_eq!(q.submit(d(0x1080,64)),Err(DmaError::Full));
    assert_eq!(q.complete(ok(b,64)),Err(DmaError::OutOfOrder));
    assert_eq!(q.outstanding(),2);
    assert_eq!(q.complete(ok(a,64)),Ok(d(0x1000,64)));
    let c=q.submit(d(0x1000,64)).unwrap();
    assert_eq!(q.complete(ok(a,64)),Err(DmaError::Stale));
    assert_eq!(q.complete(ok(b,64)),Ok(d(0x1040,64)));
    assert_eq!(q.complete(ok(c,64)),Ok(d(0x1000,64)));
    assert_eq!(q.outstanding(),0);
}
#[test]
fn invalid_descriptor_does_not_consume_slot(){
    let mut q=q();
    for(input,error)in [(d(0x1001,1),DmaError::Alignment),(d(0x0fc0,64),DmaError::Range),
      (d(0x1fc0,65),DmaError::Range),(d(0x1000,0),DmaError::Empty)]{
        assert_eq!(q.submit(input),Err(error));assert_eq!(q.outstanding(),0);
    }
    assert_eq!(q.submit(d(0x1fc0,64)).unwrap().serial,0);
}
#[test]
fn exclusive_ownership_range(){
    let mut q=q();let a=q.submit(d(0x1000,128)).unwrap();
    assert_eq!(q.submit(d(0x1040,64)),Err(DmaError::Overlap));
    assert_eq!(q.outstanding(),1);
    assert!(q.complete(ok(a,128)).is_ok());
    assert!(q.submit(d(0x1040,64)).is_ok());
}
#[test]
fn failure_completion_and_length_contract(){
    let mut q=q();let t=q.submit(d(0x1000,64)).unwrap();
    assert_eq!(q.complete(ok(t,65)),Err(DmaError::TooManyBytes));
    assert_eq!(q.complete(ok(t,63)),Err(DmaError::PartialSuccess));
    assert_eq!(q.outstanding(),1);
    assert_eq!(q.complete(Completion{ticket:t,bytes:7,success:false}),Ok(d(0x1000,64)));
    assert_eq!(q.complete(ok(t,64)),Err(DmaError::Stale));
}
#[test]
fn reset_cancels_and_fences_old_tokens(){
    let mut q=q();let old=q.submit(d(0x1000,64)).unwrap();
    assert_eq!(q.reset().unwrap(),vec![d(0x1000,64)]);
    let new=q.submit(d(0x1000,64)).unwrap();
    assert_eq!(old.serial,new.serial);assert_ne!(old.epoch,new.epoch);
    assert_eq!(q.complete(ok(old,64)),Err(DmaError::Stale));
    assert_eq!(q.complete(ok(new,64)),Ok(d(0x1000,64)));
}
#[test]
fn independent_model_for_all_short_sequences(){
    // Model only valid FIFO submit/complete/reset operations. All 3^7
    // operation sequences are compared with an independent vector of tickets.
    for encoded in 0_u32..3_u32.pow(7) {
        let(mut q,mut reference)=(q(),Vec::<(Ticket,Descriptor)>::new());
        let mut code=encoded;
        for step in 0..7 {
            match code%3{
                0=>{
                    let desc=d(0x1000+64*step,64);
                    let got=q.submit(desc);
                    if reference.len()==2{assert_eq!(got,Err(DmaError::Full));}
                    else{reference.push((got.unwrap(),desc));}
                }
                1=>{
                    if !reference.is_empty(){
                        let(t,desc)=reference.remove(0);
                        assert_eq!(q.complete(ok(t,64)),Ok(desc));
                    }
                }
                _=>{
                    let expected:Vec<_>=reference.drain(..).map(|(_,d)|d).collect();
                    assert_eq!(q.reset().unwrap(),expected);
                }
            }
            assert_eq!(q.outstanding(),reference.len());code/=3;
        }
    }
}
