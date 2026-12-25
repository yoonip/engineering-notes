// 61-thread: 스레드 생성, 이동, join
mod topic_61_thread {
    use std::thread;
    fn worker(xs: Vec<u8>) -> thread::Result<u128> {
        thread::spawn(move || xs.iter().map(|&x| u128::from(x)).sum()).join()
    }
    fn failed_worker() -> bool {
        thread::spawn(|| panic!("intentional test failure")).join().is_err()
    }

    // 예제 1: 데이터 소유권 이전과 결과
    #[test]
    fn example_1() {
        assert_eq!(worker(vec![1,2,3]).unwrap(),6);
        assert_eq!(worker(vec![]).unwrap(),0);
    }

    // 예제 2: 작업 panic을 성공으로 처리하지 않기
    #[test]
    fn example_2() {
        assert!(failed_worker());
    }
}

// 62-scoped-thread: Scoped thread와 빌린 데이터
mod topic_62_scoped_thread {
    fn sum_halves(xs: &[u32]) -> u128 {
        let (a,b) = xs.split_at(xs.len()/2);
        std::thread::scope(|s| {
            let left = s.spawn(|| a.iter().map(|&x|u128::from(x)).sum::<u128>());
            let right = s.spawn(|| b.iter().map(|&x|u128::from(x)).sum::<u128>());
            left.join().unwrap()+right.join().unwrap()
        })
    }

    // 예제 1: 홀수 길이
    #[test]
    fn example_1() {
        assert_eq!(sum_halves(&[1,2,3,4,5]),15);
    }

    // 예제 2: 빈 입력과 큰 값
    #[test]
    fn example_2() {
        assert_eq!(sum_halves(&[]),0);
        assert_eq!(sum_halves(&[u32::MAX,u32::MAX]),8589934590);
    }
}

// 63-arc: Arc와 공유 소유권
mod topic_63_arc {
    use std::sync::Arc;
    fn counts() -> (usize,usize,usize) {
        let value = Arc::new(7);
        let before = Arc::strong_count(&value);
        let copy = Arc::clone(&value);
        let during = Arc::strong_count(&value);
        drop(copy);
        (before,during,Arc::strong_count(&value))
    }
    fn read_shared() -> (u32,u32) {
        let value = Arc::new(42_u32);
        let copy = Arc::clone(&value);
        let worker = std::thread::spawn(move || *copy);
        (*value,worker.join().unwrap())
    }

    // 예제 1: 참조 계수 수명
    #[test]
    fn example_1() {
        assert_eq!(counts(),(1,2,1));
    }

    // 예제 2: 두 스레드에서 조회
    #[test]
    fn example_2() {
        assert_eq!(read_shared(),(42,42));
    }
}

// 64-mutex: Mutex와 보호된 갱신
mod topic_64_mutex {
    use std::sync::Mutex;
    fn count(workers:usize,each:u32)->u64{
        let value=Mutex::new(0_u64);
        std::thread::scope(|s|{
            for _ in 0..workers {
                let v=&value;
                s.spawn(move || {for _ in 0..each{*v.lock().unwrap()+=1;}});
            }
        });
        value.into_inner().unwrap()
    }
    fn poisoned()->bool{
        let value=Mutex::new(0);
        std::thread::scope(|s|{
            let h=s.spawn(||{let _g=value.lock().unwrap();panic!("intentional poison");});
            assert!(h.join().is_err());
        });
        value.is_poisoned()
    }

    // 예제 1: 갱신 유실 방지
    #[test]
    fn example_1() {
        assert_eq!(count(4,1000),4000);
        assert_eq!(count(0,100),0);
    }

    // 예제 2: 오염 상태를 감지
    #[test]
    fn example_2() {
        assert!(poisoned());
    }
}

// 65-rwlock: RwLock의 조회와 갱신
mod topic_65_rwlock {
    use std::sync::RwLock;
    fn snapshot(v:&RwLock<Vec<u8>>)->Vec<u8>{v.read().unwrap().clone()}
    fn publish(v:&RwLock<Vec<u8>>,next:Vec<u8>){*v.write().unwrap()=next;}

    // 예제 1: 변경 전후의 독립 스냅샷
    #[test]
    fn example_1() {
        let state=RwLock::new(vec![1,2]);
        let old=snapshot(&state);
        publish(&state,vec![3]);
        assert_eq!(old,vec![1,2]);
        assert_eq!(snapshot(&state),vec![3]);
    }

    // 예제 2: 여러 공유 조회
    #[test]
    fn example_2() {
        let state=RwLock::new(vec![7]);
        let a=state.read().unwrap();
        let b=state.read().unwrap();
        assert_eq!(&*a,&*b);
    }
}

// 66-mpsc: 채널과 소유권 전달
mod topic_66_mpsc {
    use std::sync::mpsc;
    fn exchange()->Vec<u32>{
        let(tx,rx)=mpsc::channel();
        let h=std::thread::spawn(move ||{tx.send(10).unwrap();tx.send(20).unwrap();});
        h.join().unwrap();
        rx.into_iter().collect()
    }
    fn disconnected()->bool{
        let(tx,rx)=mpsc::channel::<u8>();drop(rx);tx.send(7).is_err()
    }

    // 예제 1: 순서와 종료
    #[test]
    fn example_1() {
        assert_eq!(exchange(),vec![10,20]);
    }

    // 예제 2: 수신자 종료
    #[test]
    fn example_2() {
        assert!(disconnected());
    }
}

// 67-backpressure: 제한된 채널과 Backpressure
mod topic_67_backpressure {
    use std::sync::mpsc::{self,TrySendError};
    fn full()->Result<(),TrySendError<u8>>{
        let(tx,_rx)=mpsc::sync_channel(1);tx.send(1).unwrap();tx.try_send(2)
    }
    fn closed()->Result<(),TrySendError<u8>>{
        let(tx,rx)=mpsc::sync_channel(1);drop(rx);tx.try_send(9)
    }

    // 예제 1: 가득 찬 큐
    #[test]
    fn example_1() {
        assert_eq!(full(),Err(TrySendError::Full(2)));
    }

    // 예제 2: 종료된 큐
    #[test]
    fn example_2() {
        assert_eq!(closed(),Err(TrySendError::Disconnected(9)));
    }
}

// 68-atomic-relaxed: Atomic과 Relaxed 카운터
mod topic_68_atomic_relaxed {
    use std::sync::atomic::{AtomicU32,Ordering};
    fn count()->u32{
        let v=AtomicU32::new(0);
        std::thread::scope(|s|{
            for _ in 0..4 {s.spawn(||{for _ in 0..1000 {v.fetch_add(1,Ordering::Relaxed);}});}
        });
        v.load(Ordering::Relaxed)
    }
    fn wrapping()->(u32,u32){
        let v=AtomicU32::new(u32::MAX);
        let old=v.fetch_add(1,Ordering::Relaxed);(old,v.load(Ordering::Relaxed))
    }

    // 예제 1: 동시 원자 카운터
    #[test]
    fn example_1() {
        assert_eq!(count(),4000);
    }

    // 예제 2: 원자 덧셈의 랩
    #[test]
    fn example_2() {
        assert_eq!(wrapping(),(u32::MAX,0));
    }
}

// 69-release-acquire: Release/Acquire와 데이터 공개
mod topic_69_release_acquire {
    use std::sync::atomic::{AtomicBool,AtomicU32,Ordering};
    fn handoff(value:u32)->u32{
        let data=AtomicU32::new(0);let ready=AtomicBool::new(false);
        std::thread::scope(|s|{
            let producer=s.spawn(||{data.store(value,Ordering::Relaxed);ready.store(true,Ordering::Release);});
            let consumer=s.spawn(||{
                while !ready.load(Ordering::Acquire){std::thread::yield_now();}
                data.load(Ordering::Relaxed)
            });
            producer.join().unwrap();consumer.join().unwrap()
        })
    }

    // 예제 1: 정상 공개
    #[test]
    fn example_1() {
        assert_eq!(handoff(42),42);
    }

    // 예제 2: 경계 payload
    #[test]
    fn example_2() {
        assert_eq!(handoff(0),0);
        assert_eq!(handoff(u32::MAX),u32::MAX);
    }
}

// 70-condvar: Condvar와 조건 재검사
mod topic_70_condvar {
    use std::sync::{Condvar,Mutex};
    fn receive(initial:Option<u8>,send:u8)->u8{
        let pair=(Mutex::new(initial),Condvar::new());
        std::thread::scope(|s|{
            let h=s.spawn(||{
                let mut slot=pair.0.lock().unwrap();
                if slot.is_none(){*slot=Some(send);}
                pair.1.notify_one();
            });
            let slot=pair.1.wait_while(pair.0.lock().unwrap(),|v|v.is_none()).unwrap();
            let result=slot.unwrap();
            drop(slot);h.join().unwrap();result
        })
    }

    // 예제 1: 먼저 비어 있는 상태
    #[test]
    fn example_1() {
        assert_eq!(receive(None,7),7);
    }

    // 예제 2: 이미 준비된 값
    #[test]
    fn example_2() {
        assert_eq!(receive(Some(3),7),3);
    }
}
