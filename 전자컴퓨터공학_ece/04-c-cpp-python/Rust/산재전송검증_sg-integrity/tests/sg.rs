use rust_sg_integrity::sg::*;
fn p()->Policy{Policy{max_bytes:1024,boundary:4096,alignment:4,dma_mask:u32::MAX as u64,max_descriptors:100}}
fn s(address:u64,len:u64)->Segment{Segment{address,len}}
#[test]
fn boundary_and_noncontiguous_order(){
    let input=[s(0x1ff0,48),s(0x1000,4)];
    let d=plan(&input,p()).unwrap();
    assert_eq!(d,vec![Descriptor{dma_address:0x1ff0,len:16,logical_offset:0},
        Descriptor{dma_address:0x2000,len:32,logical_offset:16},Descriptor{dma_address:0x1000,len:4,logical_offset:48}]);
    assert_eq!(verify(&input,p(),&d),Ok(()));
}
#[test]
fn max_length_and_aligned_edge(){let d=plan(&[s(0x1000,2052)],p()).unwrap();assert_eq!(d.iter().map(|x|x.len).collect::<Vec<_>>(),vec![1024,1024,4]);}
#[test]
fn mask_and_inclusive_u64_last_byte(){
    assert_eq!(plan(&[s(0xffff_fffc,8)],p()),Err(Error::AddressRange));
    let policy=Policy{dma_mask:u64::MAX,..p()};
    let input=[s(u64::MAX-3,4)];assert!(verify(&input,policy,&plan(&input,policy).unwrap()).is_ok());
    assert_eq!(plan(&[s(u64::MAX-3,8)],policy),Err(Error::AddressRange));
}
#[test]
fn overlap_empty_alignment_and_limits(){
    assert_eq!(plan(&[s(0,4),s(0,4)],p()),Err(Error::Overlap));
    assert_eq!(plan(&[s(0,0)],p()),Err(Error::Empty));
    assert_eq!(plan(&[s(1,4)],p()),Err(Error::Alignment));
    assert_eq!(plan(&[s(0,8)],Policy{max_bytes:4,max_descriptors:1,..p()}),Err(Error::DescriptorLimit));
    assert_eq!(plan(&[s(0,4)],Policy{boundary:3,..p()}),Err(Error::Policy));
}
#[test]
fn rejects_loss_duplicate_offset_and_crossing(){
    let input=[s(0x1ff0,48)];let good=plan(&input,p()).unwrap();
    assert_eq!(verify(&input,p(),&good[..1]),Err(Error::Coverage));
    let mut d=good.clone();d[1].logical_offset=0;assert_eq!(verify(&input,p(),&d),Err(Error::Coverage));
    let mut d=good.clone();d[1].dma_address=0x1ff0;assert_eq!(verify(&input,p(),&d),Err(Error::Coverage));
    let d=[Descriptor{dma_address:0x1ff0,len:48,logical_offset:0}];assert_eq!(verify(&input,p(),&d),Err(Error::Coverage));
}
#[test]
fn exhaustive_small_byte_coverage(){
    let mut cases=0;
    for start in 0..32_u64{for len in 1..=32_u64{for boundary in [4,8,16,32]{for max in [1,3,7,16]{
        let policy=Policy{max_bytes:max,boundary,alignment:1,dma_mask:255,max_descriptors:128};
        let input=[s(start,len)];let descriptors=plan(&input,policy).unwrap();
        assert_eq!(verify(&input,policy,&descriptors),Ok(()));
        let actual=descriptors.iter().flat_map(|d|d.dma_address..d.dma_address+u64::from(d.len)).collect::<Vec<_>>();
        assert_eq!(actual,(start..start+len).collect::<Vec<_>>());
        cases+=1;
    }}}}
    assert_eq!(cases,16384);
}
