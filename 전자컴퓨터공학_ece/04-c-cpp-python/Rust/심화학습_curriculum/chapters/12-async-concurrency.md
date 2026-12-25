# 비동기·원자적 상태·동시성 심화

[전체 학습 목록](../README.md) · [실행 소스](../src/ch12.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 111. Pin과 주소 안정성

Pin<P>는 해당 포인터가 가리키는 !Unpin 값의 이동을 제한하는 계약입니다. Box::pin의 소유 핸들을 이동해도 힙의 대상 주소는 유지됩니다. 일반 Unpin 값에는 같은 제한이 필요하지 않습니다.

### 구현과 문법

```rust
use std::{marker::PhantomPinned,pin::Pin};
struct Fixed { value:u32, _pin:PhantomPinned }
fn new(v:u32)->Pin<Box<Fixed>>{Box::pin(Fixed{value:v,_pin:PhantomPinned})}
fn address(x:Pin<&Fixed>)->*const Fixed{x.get_ref() as *const Fixed}
```

### 실제 실행 예제

1. 핸들을 이동해도 대상 주소 유지

```rust
let a=new(7);let p=address(a.as_ref());
let b=a;assert_eq!(address(b.as_ref()),p);assert_eq!(b.value,7);
```

2. Unpin 값의 가변 접근

```rust
let mut v=Box::pin(9_u32);*v.as_mut().get_mut()=10;assert_eq!(*v,10);
```

### 실무 적용과 범위

자기 참조 또는 async 상태 기계가 주소 안정성을 요구하는 이유를 이해합니다.

## 112. Future와 Poll::Pending/Ready

Future는 poll을 호출받을 때 진행하며 완료되면 Ready를 반환합니다. Pending일 때 다시 poll할 필요가 있다면 waker에 알리는 계약을 지켜야 합니다. 아래의 Future는 한 번 스스로 깨우는 교육용 구현입니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. Pending과 깨움, 다음 poll 완료

```rust
let signal=Arc::new(Signal::default());let w=Waker::from(signal.clone());let mut cx=Context::from_waker(&w);
let mut f=Box::pin(OncePending(false));
assert_eq!(f.as_mut().poll(&mut cx),Poll::Pending);
assert_eq!(signal.0.load(Ordering::Relaxed),1);
assert_eq!(f.as_mut().poll(&mut cx),Poll::Ready(7));
```

2. 처음부터 준비된 Future

```rust
let w=Waker::from(Arc::new(Signal::default()));let mut cx=Context::from_waker(&w);
let mut f=Box::pin(OncePending(true));
assert_eq!(f.as_mut().poll(&mut cx),Poll::Ready(7));
```

### 실무 적용과 범위

비동기 통신의 대기와 완료를 분리하고, Pending을 무한 바쁜 대기로 처리하지 않습니다.

## 113. async/await와 완료된 Future

async fn은 즉시 결과가 아니라 Future를 만듭니다. await는 내부 Future를 poll하며 완료값을 사용합니다. 아래는 내부 ready가 즉시 완료되므로 단 한 번 poll합니다. 범용 executor가 아닙니다.

### 구현과 문법

```rust
use std::{future::{Future,ready},task::{Context,Poll,Waker}};
async fn scaled(n:u32)->Option<u32>{let x=ready(n).await;x.checked_mul(2)}
fn poll_ready<F:Future>(f:F)->Poll<F::Output>{
    let mut f=Box::pin(f);let mut cx=Context::from_waker(Waker::noop());f.as_mut().poll(&mut cx)
}
```

### 실제 실행 예제

1. 정상 비동기 계산

```rust
assert_eq!(poll_ready(scaled(21)),Poll::Ready(Some(42)));
```

2. 비동기 오류 전달

```rust
assert_eq!(poll_ready(scaled(u32::MAX)),Poll::Ready(None));
assert_eq!(poll_ready(scaled(0)),Poll::Ready(Some(0)));
```

### 실무 적용과 범위

비동기 API의 합성과 동기 검증 함수를 분리합니다. 실제 Tokio 같은 런타임의 스케줄링은 별도 학습입니다.

## 114. Future 취소와 RAII 정리

아직 완료되지 않은 Future를 drop하면 그 Future 내부에 저장된 소유 자원이 drop됩니다. 외부로 이미 전송한 I/O나 다른 작업이 취소된다는 의미는 아닙니다.

### 구현과 문법

```rust
use std::{future::{Future,pending},sync::{Arc,atomic::{AtomicUsize,Ordering}},task::{Context,Poll,Waker}};
struct Guard(Arc<AtomicUsize>);
impl Drop for Guard{fn drop(&mut self){self.0.fetch_add(1,Ordering::Relaxed);}}
async fn waiting(guard:Guard){pending::<()>().await;drop(guard);}
async fn completed(guard:Guard){drop(guard);}
fn poll_once<F:Future>(f:std::pin::Pin<&mut F>)->Poll<F::Output>{
    let mut cx=Context::from_waker(Waker::noop());f.poll(&mut cx)
}
```

### 실제 실행 예제

1. Pending 상태에서 취소

```rust
let n=Arc::new(AtomicUsize::new(0));let mut f=Box::pin(waiting(Guard(n.clone())));
assert_eq!(poll_once(f.as_mut()),Poll::Pending);assert_eq!(n.load(Ordering::Relaxed),0);
drop(f);assert_eq!(n.load(Ordering::Relaxed),1);
```

2. 정상 완료 경로

```rust
let n=Arc::new(AtomicUsize::new(0));let mut f=Box::pin(completed(Guard(n.clone())));
assert_eq!(poll_once(f.as_mut()),Poll::Ready(()));drop(f);assert_eq!(n.load(Ordering::Relaxed),1);
```

### 실무 적용과 범위

비동기 시험 작업 중단 시 자원 정리와 외부 장치의 별도 중단 명령을 구별합니다.

## 115. Send와 Sync의 타입 제약

Send는 소유값을 스레드 경계로 이동할 수 있음을, Sync는 공유 참조를 스레드 경계로 보낼 수 있음을 뜻합니다. 타입 제약은 경쟁 상태를 방지하는 설계의 일부이며 모든 논리 오류를 막는 것은 아닙니다.

### 구현과 문법

```rust
fn require_send<T:Send>(v:T)->T{v}
fn require_sync<T:Sync>(v:&T)->&T{v}
fn share(v:std::sync::Arc<u32>)->u32{std::thread::spawn(move||*v).join().unwrap()}
```

### 실제 실행 예제

1. 소유 값 이동

```rust
let data=require_send(vec![1,2]);assert_eq!(data,vec![1,2]);
```

2. 공유 설정

```rust
let v=require_sync(&42_u32);assert_eq!(*v,42);
assert_eq!(share(std::sync::Arc::new(9)),9);
```

### 실무 적용과 범위

공유 설정 타입과 스레드 작업 API에서 타입 수준의 안전성을 확인합니다.

## 116. OnceLock과 한 번 초기화

OnceLock은 스레드 안전한 한 번 초기화 셀입니다. get은 아직 초기화되지 않았으면 None이고 set은 이미 초기화되어 있으면 원래 입력을 반환합니다.

### 구현과 문법

```rust
use std::sync::OnceLock;
fn initialize(cell:&OnceLock<u32>,value:u32)->Result<(),u32>{cell.set(value)}
fn read(cell:&OnceLock<u32>)->Option<u32>{cell.get().copied()}
```

### 실제 실행 예제

1. 초기화 전후와 중복 거절

```rust
let c=OnceLock::new();assert_eq!(read(&c),None);
assert_eq!(initialize(&c,7),Ok(()));assert_eq!(initialize(&c,8),Err(8));assert_eq!(read(&c),Some(7));
```

2. 두 스레드에서 조회

```rust
let c=OnceLock::new();c.set(9).unwrap();
std::thread::scope(|s|{let h=s.spawn(||read(&c));assert_eq!(h.join().unwrap(),Some(9));assert_eq!(read(&c),Some(9));});
```

### 실무 적용과 범위

한 프로세스의 읽기 전용 구성이나 초기화된 기준 테이블에 활용합니다.

## 117. 원자적 Compare-and-swap

compare_exchange는 기대값이 맞을 때만 새 값으로 교체하고 이전 값 또는 실제값을 반환합니다. 실패 Ordering에는 Release/AcqRel을 사용할 수 없습니다. 아래는 단일 원자 상태의 모형입니다.

### 구현과 문법

```rust
use std::sync::atomic::{AtomicU32,Ordering};
fn transition(s:&AtomicU32,from:u32,to:u32)->Result<u32,u32>{
    s.compare_exchange(from,to,Ordering::AcqRel,Ordering::Acquire)
}
```

### 실제 실행 예제

1. 기대값 일치

```rust
let s=AtomicU32::new(0);
assert_eq!(transition(&s,0,1),Ok(0));assert_eq!(s.load(Ordering::Acquire),1);
```

2. 기대값 불일치

```rust
let s=AtomicU32::new(2);
assert_eq!(transition(&s,0,1),Err(2));assert_eq!(s.load(Ordering::Acquire),2);
```

### 실무 적용과 범위

작업 상태의 한 번 전이, 카운터 초기화 등에서 동시 조건 갱신을 표현합니다.

## 118. Barrier와 단계 동기화

Barrier는 정해진 참가자가 모두 도착할 때까지 기다립니다. 참가자 수를 잘못 설정하면 대기 상태가 끝나지 않을 수 있으므로 스레드 수와 함께 설계합니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 복수 참가자

```rust
assert_eq!(phases(4),(4,1));
```

2. 한 참가자

```rust
assert_eq!(phases(1),(1,1));
```

### 실무 적용과 범위

여러 시험 작업이 같은 초기화 단계를 지나야 다음 단계로 진행하는 모형입니다.

## 119. 스레드 결과 집계와 실패 전파

작업 자체의 Result와 join의 Result는 다른 실패 층입니다. 아래는 작업 함수에서 반환한 오류와 스레드 panic을 구별합니다.

### 구현과 문법

```rust
#[derive(Debug,PartialEq,Eq)]
enum WorkerError{Task(&'static str),Panic}
fn execute(job:impl FnOnce()->Result<u32,&'static str>+Send+'static)->Result<u32,WorkerError>{
    std::thread::spawn(job).join().map_err(|_|WorkerError::Panic)?.map_err(WorkerError::Task)
}
```

### 실제 실행 예제

1. 정상 실행

```rust
assert_eq!(execute(||Ok(7)),Ok(7));
```

2. 두 실패 층

```rust
assert_eq!(execute(||Err("timeout")),Err(WorkerError::Task("timeout")));
assert_eq!(execute(||panic!("intentional")),Err(WorkerError::Panic));
```

### 실무 적용과 범위

병렬 검증에서 일부 작업이 실패하거나 중단된 경우 전체 PASS로 처리하지 않습니다.

## 120. Cargo feature와 조건부 컴파일

Cargo feature는 선택적인 컴파일 구성입니다. cfg!는 조건의 bool 값을 만들고 #[cfg]는 항목 자체를 포함하거나 제외합니다. 기본·활성화 구성을 각각 검증합니다.

### 구현과 문법

```rust
#[cfg(feature="diagnostics")]
fn label()->&'static str{"diagnostics"}
#[cfg(not(feature="diagnostics"))]
fn label()->&'static str{"standard"}
fn enabled()->bool{cfg!(feature="diagnostics")}
```

### 실제 실행 예제

1. 활성 구성과 문자열 일치

```rust
assert_eq!(label(),if enabled(){"diagnostics"}else{"standard"});
```

2. 조건부 항목 실행

```rust
#[cfg(feature="diagnostics")]
assert_eq!(label(),"diagnostics");
#[cfg(not(feature="diagnostics"))]
assert_eq!(label(),"standard");
```

### 실무 적용과 범위

추가 진단 기능을 컴파일 시점에 선택하되 기본 빌드의 동작도 검사합니다.

