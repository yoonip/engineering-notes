# 동시성·스레드·공유 상태

[전체 학습 목록](../README.md) · [실행 소스](../src/ch07.rs) · [검증 기록](../VALIDATION.md)

이 장의 예제는 독립적인 Rust 연습 문제입니다. 각 예제의 assert는 입력과 예상 결과의 실행 가능한 계약입니다. 소스 파일에 있는 동일한 구현과 검사를 함께 실행합니다.

## 61. 스레드 생성, 이동, join

thread::spawn은 작업을 별도 스레드에서 실행합니다. move 클로저는 캡처한 소유 값을 스레드로 이동시킬 수 있고 join은 완료 결과 또는 panic을 전달합니다.

### 구현과 문법

```rust
use std::thread;
fn worker(xs: Vec<u8>) -> thread::Result<u128> {
    thread::spawn(move || xs.iter().map(|&x| u128::from(x)).sum()).join()
}
fn failed_worker() -> bool {
    thread::spawn(|| panic!("intentional test failure")).join().is_err()
}
```

### 실제 실행 예제

1. 데이터 소유권 이전과 결과

```rust
assert_eq!(worker(vec![1,2,3]).unwrap(),6);
assert_eq!(worker(vec![]).unwrap(),0);
```

2. 작업 panic을 성공으로 처리하지 않기

```rust
assert!(failed_worker());
```

### 실무 적용과 범위

호스트 시험 데이터의 독립 연산을 병렬화하되 작업 실패도 전체 판정에 반영합니다.

## 62. Scoped thread와 빌린 데이터

thread::scope는 범위를 나가기 전에 스레드를 합류시킵니다. 따라서 그 범위보다 오래 살아 있는 데이터의 참조를 사용할 수 있습니다.

### 구현과 문법

```rust
fn sum_halves(xs: &[u32]) -> u128 {
    let (a,b) = xs.split_at(xs.len()/2);
    std::thread::scope(|s| {
        let left = s.spawn(|| a.iter().map(|&x|u128::from(x)).sum::<u128>());
        let right = s.spawn(|| b.iter().map(|&x|u128::from(x)).sum::<u128>());
        left.join().unwrap()+right.join().unwrap()
    })
}
```

### 실제 실행 예제

1. 홀수 길이

```rust
assert_eq!(sum_halves(&[1,2,3,4,5]),15);
```

2. 빈 입력과 큰 값

```rust
assert_eq!(sum_halves(&[]),0);
assert_eq!(sum_halves(&[u32::MAX,u32::MAX]),8589934590);
```

### 실무 적용과 범위

대형 수집 버퍼를 복제하지 않고 여러 구간의 합계를 계산합니다.

## 63. Arc와 공유 소유권

Arc는 원자적 참조 계수 기반 공유 소유권입니다. Arc 자체가 내부 데이터를 가변으로 만드는 것은 아니며, 변경에는 Mutex 등 별도 규칙이 필요합니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 참조 계수 수명

```rust
assert_eq!(counts(),(1,2,1));
```

2. 두 스레드에서 조회

```rust
assert_eq!(read_shared(),(42,42));
```

### 실무 적용과 범위

여러 시험 작업에서 불변 기준 설정을 함께 참조합니다.

## 64. Mutex와 보호된 갱신

Mutex는 한 시점에 한 보호자가 내부 값에 접근하도록 합니다. lock은 Result를 반환하며 panic으로 잠금이 오염될 수 있습니다. guard의 스코프를 짧게 유지합니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 갱신 유실 방지

```rust
assert_eq!(count(4,1000),4000);
assert_eq!(count(0,100),0);
```

2. 오염 상태를 감지

```rust
assert!(poisoned());
```

### 실무 적용과 범위

여러 작업의 누적 시험 결과를 하나의 보호된 카운터에 기록합니다.

## 65. RwLock의 조회와 갱신

RwLock은 복수의 읽기 guard 또는 하나의 쓰기 guard를 허용합니다. 읽기 우선·쓰기 우선의 공정성은 플랫폼에 따라 달라질 수 있습니다.

### 구현과 문법

```rust
use std::sync::RwLock;
fn snapshot(v:&RwLock<Vec<u8>>)->Vec<u8>{v.read().unwrap().clone()}
fn publish(v:&RwLock<Vec<u8>>,next:Vec<u8>){*v.write().unwrap()=next;}
```

### 실제 실행 예제

1. 변경 전후의 독립 스냅샷

```rust
let state=RwLock::new(vec![1,2]);
let old=snapshot(&state);
publish(&state,vec![3]);
assert_eq!(old,vec![1,2]);
assert_eq!(snapshot(&state),vec![3]);
```

2. 여러 공유 조회

```rust
let state=RwLock::new(vec![7]);
let a=state.read().unwrap();
let b=state.read().unwrap();
assert_eq!(&*a,&*b);
```

### 실무 적용과 범위

읽기가 많은 구성 스냅샷에 활용하지만 쓰기와 교착의 설계도 필요합니다.

## 66. 채널과 소유권 전달

mpsc 채널은 여러 송신자와 하나의 수신자를 연결합니다. send는 값을 이동시키고, 모든 송신자가 사라지면 수신자는 종료를 관측할 수 있습니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 순서와 종료

```rust
assert_eq!(exchange(),vec![10,20]);
```

2. 수신자 종료

```rust
assert!(disconnected());
```

### 실무 적용과 범위

작업 스레드가 결과를 한 판정 스레드로 전달하는 방식입니다.

## 67. 제한된 채널과 Backpressure

sync_channel은 정해진 용량을 갖습니다. try_send는 가득 찬 경우 블로킹하지 않고 Full과 원래 값을 돌려줍니다. 수신자가 없으면 Disconnected입니다.

### 구현과 문법

```rust
use std::sync::mpsc::{self,TrySendError};
fn full()->Result<(),TrySendError<u8>>{
    let(tx,_rx)=mpsc::sync_channel(1);tx.send(1).unwrap();tx.try_send(2)
}
fn closed()->Result<(),TrySendError<u8>>{
    let(tx,rx)=mpsc::sync_channel(1);drop(rx);tx.try_send(9)
}
```

### 실제 실행 예제

1. 가득 찬 큐

```rust
assert_eq!(full(),Err(TrySendError::Full(2)));
```

2. 종료된 큐

```rust
assert_eq!(closed(),Err(TrySendError::Disconnected(9)));
```

### 실무 적용과 범위

로그나 작업이 생산 속도를 따라가지 못할 때 손실·대기·거절 정책을 정합니다.

## 68. Atomic과 Relaxed 카운터

fetch_add는 원자적 읽기-수정-쓰기입니다. Relaxed는 개별 원자값의 연산을 보장하지만 다른 메모리의 공개 순서를 제공하지 않습니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 동시 원자 카운터

```rust
assert_eq!(count(),4000);
```

2. 원자 덧셈의 랩

```rust
assert_eq!(wrapping(),(u32::MAX,0));
```

### 실무 적용과 범위

독립 발생 횟수의 계수와 데이터가 준비되었다는 신호를 구분합니다.

## 69. Release/Acquire와 데이터 공개

Release store를 관측하는 Acquire load는 그 이전의 쓰기를 동기화합니다. 이 예는 모든 공유 값을 원자 타입으로 표현하고 단일 생산자/소비자 조건을 사용합니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 정상 공개

```rust
assert_eq!(handoff(42),42);
```

2. 경계 payload

```rust
assert_eq!(handoff(0),0);
assert_eq!(handoff(u32::MAX),u32::MAX);
```

### 실무 적용과 범위

CPU 스레드 사이의 소프트웨어 공개 순서를 학습합니다. DMA 장치 캐시 유지·배리어는 별도 규칙입니다.

## 70. Condvar와 조건 재검사

조건변수의 wait는 잠금을 놓고 대기한 뒤 다시 획득합니다. 허위 깨움이 가능하므로 wait_while 또는 루프로 상태 조건을 재검사합니다.

### 구현과 문법

```rust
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
```

### 실제 실행 예제

1. 먼저 비어 있는 상태

```rust
assert_eq!(receive(None,7),7);
```

2. 이미 준비된 값

```rust
assert_eq!(receive(Some(3),7),3);
```

### 실무 적용과 범위

작업 큐의 준비·종료 상태를 기다릴 때 알림 자체와 실제 조건을 구분합니다.

