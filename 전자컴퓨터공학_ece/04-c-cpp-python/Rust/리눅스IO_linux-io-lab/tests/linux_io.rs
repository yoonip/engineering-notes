use rust_linux_io_lab::{notification::{channel,Completion},shared::Region};
use std::{io::ErrorKind,time::Duration};

#[test]
fn actual_shared_mapping_visibility_and_lifetime(){
    let region=Region::new(4096).unwrap();
    let(mut a,mut b)=(region.map().unwrap(),region.map().unwrap());
    let mut out=[0xff;4];
    b.read_at(0,&mut out).unwrap();assert_eq!(out,[0;4]);
    a.write_at(128,&[0x12,0x34,0x56,0x78]).unwrap();
    b.read_at(128,&mut out).unwrap();assert_eq!(out,[0x12,0x34,0x56,0x78]);
    b.write_at(129,&[0xab,0xcd]).unwrap();
    drop(region);drop(b); // The live mmap survives closing the memfd.
    a.read_at(128,&mut out).unwrap();assert_eq!(out,[0x12,0xab,0xcd,0x78]);
}
#[test]
fn mapping_bounds_and_rejected_size(){
    assert!(Region::new(0).is_err());assert!(Region::new(1024*1024+1).is_err());
    let r=Region::new(16).unwrap();let mut a=r.map().unwrap();
    a.write_at(15,&[7]).unwrap();
    assert!(a.write_at(15,&[8,9]).is_err());assert!(a.write_at(usize::MAX,&[1]).is_err());
    assert!(a.read_at(16,&mut[0]).is_err());
    a.read_at(16,&mut[]).unwrap();
    let mut out=[0];a.read_at(15,&mut out).unwrap();assert_eq!(out,[7]);
}
fn completion(serial:u64)->Completion{Completion{generation:3,serial,bytes:64}}
#[test]
fn eventfd_coalesces_and_epoll_drains_queue(){
    let(tx,mut rx)=channel(4).unwrap();
    for i in 0..4{tx.send(completion(i)).unwrap();}
    let batch=rx.receive(Duration::ZERO).unwrap().unwrap();
    assert_eq!(batch,(0..4).map(completion).collect::<Vec<_>>());
    assert_eq!(rx.receive(Duration::ZERO).unwrap(),None);
}
#[test]
fn actual_thread_notification_and_timeout(){
    let(tx,mut rx)=channel(4).unwrap();
    assert_eq!(rx.receive(Duration::from_millis(2)).unwrap(),None);
    let worker=std::thread::spawn(move||tx.send(completion(19)).unwrap());
    assert_eq!(rx.receive(Duration::from_secs(2)).unwrap(),Some(vec![completion(19)]));
    worker.join().unwrap();
    assert_eq!(rx.receive(Duration::ZERO).unwrap(),None);
}
#[test]
fn full_queue_rejection_does_not_signal(){
    let(tx,mut rx)=channel(1).unwrap();
    tx.send(completion(1)).unwrap();
    assert_eq!(tx.send(completion(2)).unwrap_err().kind(),ErrorKind::WouldBlock);
    assert_eq!(rx.receive(Duration::ZERO).unwrap(),Some(vec![completion(1)]));
    tx.send(completion(2)).unwrap();
    assert_eq!(rx.receive(Duration::ZERO).unwrap(),Some(vec![completion(2)]));
    assert_eq!(rx.receive(Duration::ZERO).unwrap(),None);
}
#[test]
fn independent_producers_all_completions_once(){
    let(tx,mut rx)=channel(128).unwrap();
    let first=tx.clone();let a=std::thread::spawn(move||{for i in 0..64{first.send(completion(i)).unwrap();}});
    let b=std::thread::spawn(move||{for i in 64..128{tx.send(completion(i)).unwrap();}});
    let mut seen=Vec::new();
    while seen.len()<128{
        let batch=rx.receive(Duration::from_secs(2)).unwrap().expect("notification timeout");
        seen.extend(batch.into_iter().map(|c|c.serial));
    }
    a.join().unwrap();b.join().unwrap();seen.sort_unstable();
    assert_eq!(seen,(0..128).collect::<Vec<_>>());
    assert_eq!(rx.receive(Duration::ZERO).unwrap(),None);
}
#[test]
fn invalid_capacity_and_excess_wait_are_errors(){
    assert!(channel(0).is_err());assert!(channel(4097).is_err());
    let(_,mut rx)=channel(1).unwrap();
    assert_eq!(rx.receive(Duration::from_secs(61)).unwrap_err().kind(),ErrorKind::InvalidInput);
}
