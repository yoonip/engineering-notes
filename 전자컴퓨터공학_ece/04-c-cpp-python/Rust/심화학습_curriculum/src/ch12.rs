// 111-pin: Pin과 주소 안정성
mod topic_111_pin {
    use std::{marker::PhantomPinned,pin::Pin};
    struct Fixed { value:u32, _pin:PhantomPinned }
    fn new(v:u32)->Pin<Box<Fixed>>{Box::pin(Fixed{value:v,_pin:PhantomPinned})}
    fn address(x:Pin<&Fixed>)->*const Fixed{x.get_ref() as *const Fixed}

    // 예제 1: 핸들을 이동해도 대상 주소 유지
    #[test]
    fn example_1() {
        let a=new(7);let p=address(a.as_ref());
        let b=a;assert_eq!(address(b.as_ref()),p);assert_eq!(b.value,7);
    }

    // 예제 2: Unpin 값의 가변 접근
    #[test]
    fn example_2() {
        let mut v=Box::pin(9_u32);*v.as_mut().get_mut()=10;assert_eq!(*v,10);
    }
}

// 112-future-poll: Future와 Poll::Pending/Ready
mod topic_112_future_poll {
    use std::{future::Future,pin::Pin,sync::{Arc,atomic::{AtomicUsize,Ordering}},task::{Context,Poll,Wake,Waker}};
    #[derive(Default)]
    struct Signal(AtomicUsize);
    impl Wake for Signal{fn wake(self:Arc<Self>){self.0.fetch_add(1,Ordering::Relaxed);}}
    struct OncePending(bool);
    impl Future for OncePending{
        type Output=u32;
        fn poll(mut self:Pin<&mut Self>,cx:&mut Context<'_>)->Poll<u32>{
            if self.0{Poll::Ready(7)}else{self.0=true;cx.waker().wake_by_ref();Poll::Pending}
        }
    }

    // 예제 1: Pending과 깨움, 다음 poll 완료
    #[test]
    fn example_1() {
        let signal=Arc::new(Signal::default());let w=Waker::from(signal.clone());let mut cx=Context::from_waker(&w);
        let mut f=Box::pin(OncePending(false));
        assert_eq!(f.as_mut().poll(&mut cx),Poll::Pending);
        assert_eq!(signal.0.load(Ordering::Relaxed),1);
        assert_eq!(f.as_mut().poll(&mut cx),Poll::Ready(7));
    }

    // 예제 2: 처음부터 준비된 Future
    #[test]
    fn example_2() {
        let w=Waker::from(Arc::new(Signal::default()));let mut cx=Context::from_waker(&w);
        let mut f=Box::pin(OncePending(true));
        assert_eq!(f.as_mut().poll(&mut cx),Poll::Ready(7));
    }
}

// 113-async-await: async/await와 완료된 Future
mod topic_113_async_await {
    use std::{future::{Future,ready},task::{Context,Poll,Waker}};
    async fn scaled(n:u32)->Option<u32>{let x=ready(n).await;x.checked_mul(2)}
    fn poll_ready<F:Future>(f:F)->Poll<F::Output>{
        let mut f=Box::pin(f);let mut cx=Context::from_waker(Waker::noop());f.as_mut().poll(&mut cx)
    }

    // 예제 1: 정상 비동기 계산
    #[test]
    fn example_1() {
        assert_eq!(poll_ready(scaled(21)),Poll::Ready(Some(42)));
    }

    // 예제 2: 비동기 오류 전달
    #[test]
    fn example_2() {
        assert_eq!(poll_ready(scaled(u32::MAX)),Poll::Ready(None));
        assert_eq!(poll_ready(scaled(0)),Poll::Ready(Some(0)));
    }
}

// 114-cancellation: Future 취소와 RAII 정리
mod topic_114_cancellation {
    use std::{future::{Future,pending},sync::{Arc,atomic::{AtomicUsize,Ordering}},task::{Context,Poll,Waker}};
    struct Guard(Arc<AtomicUsize>);
    impl Drop for Guard{fn drop(&mut self){self.0.fetch_add(1,Ordering::Relaxed);}}
    async fn waiting(guard:Guard){pending::<()>().await;drop(guard);}
    async fn completed(guard:Guard){drop(guard);}
    fn poll_once<F:Future>(f:std::pin::Pin<&mut F>)->Poll<F::Output>{
        let mut cx=Context::from_waker(Waker::noop());f.poll(&mut cx)
    }

    // 예제 1: Pending 상태에서 취소
    #[test]
    fn example_1() {
        let n=Arc::new(AtomicUsize::new(0));let mut f=Box::pin(waiting(Guard(n.clone())));
        assert_eq!(poll_once(f.as_mut()),Poll::Pending);assert_eq!(n.load(Ordering::Relaxed),0);
        drop(f);assert_eq!(n.load(Ordering::Relaxed),1);
    }

    // 예제 2: 정상 완료 경로
    #[test]
    fn example_2() {
        let n=Arc::new(AtomicUsize::new(0));let mut f=Box::pin(completed(Guard(n.clone())));
        assert_eq!(poll_once(f.as_mut()),Poll::Ready(()));drop(f);assert_eq!(n.load(Ordering::Relaxed),1);
    }
}

// 115-send-sync: Send와 Sync의 타입 제약
mod topic_115_send_sync {
    fn require_send<T:Send>(v:T)->T{v}
    fn require_sync<T:Sync>(v:&T)->&T{v}
    fn share(v:std::sync::Arc<u32>)->u32{std::thread::spawn(move||*v).join().unwrap()}

    // 예제 1: 소유 값 이동
    #[test]
    fn example_1() {
        let data=require_send(vec![1,2]);assert_eq!(data,vec![1,2]);
    }

    // 예제 2: 공유 설정
    #[test]
    fn example_2() {
        let v=require_sync(&42_u32);assert_eq!(*v,42);
        assert_eq!(share(std::sync::Arc::new(9)),9);
    }
}

// 116-oncelock: OnceLock과 한 번 초기화
mod topic_116_oncelock {
    use std::sync::OnceLock;
    fn initialize(cell:&OnceLock<u32>,value:u32)->Result<(),u32>{cell.set(value)}
    fn read(cell:&OnceLock<u32>)->Option<u32>{cell.get().copied()}

    // 예제 1: 초기화 전후와 중복 거절
    #[test]
    fn example_1() {
        let c=OnceLock::new();assert_eq!(read(&c),None);
        assert_eq!(initialize(&c,7),Ok(()));assert_eq!(initialize(&c,8),Err(8));assert_eq!(read(&c),Some(7));
    }

    // 예제 2: 두 스레드에서 조회
    #[test]
    fn example_2() {
        let c=OnceLock::new();c.set(9).unwrap();
        std::thread::scope(|s|{let h=s.spawn(||read(&c));assert_eq!(h.join().unwrap(),Some(9));assert_eq!(read(&c),Some(9));});
    }
}

// 117-cas: 원자적 Compare-and-swap
mod topic_117_cas {
    use std::sync::atomic::{AtomicU32,Ordering};
    fn transition(s:&AtomicU32,from:u32,to:u32)->Result<u32,u32>{
        s.compare_exchange(from,to,Ordering::AcqRel,Ordering::Acquire)
    }

    // 예제 1: 기대값 일치
    #[test]
    fn example_1() {
        let s=AtomicU32::new(0);
        assert_eq!(transition(&s,0,1),Ok(0));assert_eq!(s.load(Ordering::Acquire),1);
    }

    // 예제 2: 기대값 불일치
    #[test]
    fn example_2() {
        let s=AtomicU32::new(2);
        assert_eq!(transition(&s,0,1),Err(2));assert_eq!(s.load(Ordering::Acquire),2);
    }
}

// 118-barrier: Barrier와 단계 동기화
mod topic_118_barrier {
    use std::sync::{Barrier,atomic::{AtomicU32,Ordering}};
    fn phases(workers:u32)->(u32,u32){
        let barrier=Barrier::new(workers as usize);
        let arrived=AtomicU32::new(0);let leaders=AtomicU32::new(0);
        std::thread::scope(|s|{
            for _ in 0..workers{
                s.spawn(||{arrived.fetch_add(1,Ordering::Relaxed);
                    if barrier.wait().is_leader(){leaders.fetch_add(1,Ordering::Relaxed);}
                    assert_eq!(arrived.load(Ordering::Relaxed),workers);
                });
            }
        });
        (arrived.load(Ordering::Relaxed),leaders.load(Ordering::Relaxed))
    }

    // 예제 1: 복수 참가자
    #[test]
    fn example_1() {
        assert_eq!(phases(4),(4,1));
    }

    // 예제 2: 한 참가자
    #[test]
    fn example_2() {
        assert_eq!(phases(1),(1,1));
    }
}

// 119-join-result: 스레드 결과 집계와 실패 전파
mod topic_119_join_result {
    #[derive(Debug,PartialEq,Eq)]
    enum WorkerError{Task(&'static str),Panic}
    fn execute(job:impl FnOnce()->Result<u32,&'static str>+Send+'static)->Result<u32,WorkerError>{
        std::thread::spawn(job).join().map_err(|_|WorkerError::Panic)?.map_err(WorkerError::Task)
    }

    // 예제 1: 정상 실행
    #[test]
    fn example_1() {
        assert_eq!(execute(||Ok(7)),Ok(7));
    }

    // 예제 2: 두 실패 층
    #[test]
    fn example_2() {
        assert_eq!(execute(||Err("timeout")),Err(WorkerError::Task("timeout")));
        assert_eq!(execute(||panic!("intentional")),Err(WorkerError::Panic));
    }
}

// 120-cfg: Cargo feature와 조건부 컴파일
mod topic_120_cfg {
    #[cfg(feature="diagnostics")]
    fn label()->&'static str{"diagnostics"}
    #[cfg(not(feature="diagnostics"))]
    fn label()->&'static str{"standard"}
    fn enabled()->bool{cfg!(feature="diagnostics")}

    // 예제 1: 활성 구성과 문자열 일치
    #[test]
    fn example_1() {
        assert_eq!(label(),if enabled(){"diagnostics"}else{"standard"});
    }

    // 예제 2: 조건부 항목 실행
    #[test]
    fn example_2() {
        #[cfg(feature="diagnostics")]
        assert_eq!(label(),"diagnostics");
        #[cfg(not(feature="diagnostics"))]
        assert_eq!(label(),"standard");
    }
}
