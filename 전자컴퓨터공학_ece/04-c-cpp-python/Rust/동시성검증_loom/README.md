# Rust 동시성 오류 재현과 Loom 모델 검사

[전체 Rust 학습](../README.md) · [실제 테스트](tests/ordering.rs) · [검증 기록](VALIDATION.md)

여러 스레드의 작업이 항상 같은 순서로 수행되는 것은 아닙니다. 일반적인 반복 실행은 드물게 발생하는 데이터 공개 오류, 중복 소유권 획득, 리셋과 완료 간 경쟁을 놓칠 수 있습니다. 이 프로젝트는 Loom 0.7.2의 모델링된 원자 연산과 스레드를 사용해 작은 CPU 동시성 모형의 실행 순서를 탐색합니다. 정상 모델을 검사하는 것뿐 아니라 의도적으로 오류가 있는 모델의 assertion 실패까지 관측합니다.

실제 CPU 아키텍처의 모든 실행, 장치 DMA, Linux kernel DMA barrier, 캐시 유지보수, MMIO 또는 전체 C11 메모리 모델을 증명한 결과는 아닙니다. Loom 자체의 메모리 모델 제한을 고려해야 합니다.

## 1. 데이터 공개 순서 (Publication)

생산자가 payload=42를 기록하고 ready=true로 공개합니다. 소비자가 ready=true를 읽으면 payload도 42여야 한다는 계약입니다.

```text
Producer                         Consumer
payload.store(42, Relaxed)
ready.store(true, Release)   --> ready.load(Acquire) == true
                                 payload.load(Relaxed) == 42
```

동일 atomic flag에서 Release의 값을 Acquire가 관측하면 그 이전 쓰기와 그 이후 읽기의 순서 관계가 성립합니다. 데이터 자체를 원자 정수로 모델링했으므로 잘못된 variant에서도 Rust의 비원자 데이터 경쟁을 실행하지 않습니다.

예제 1: release_acquire_publication은 정상 모델의 모든 탐색된 실행에서 stale payload assertion이 발생하지 않음을 검사합니다.  
예제 2: relaxed_publication_mutant는 flag의 store/load를 모두 Relaxed로 바꿉니다. 각 원자 값의 접근은 원자적이지만 두 원자 변수 사이의 공개 순서를 보장하지 않아 예상 오류가 검출됩니다.

실제 장치에서의 DMA 완료 flag는 장치/CPU의 메모리 타입 및 일관성 규칙에 따릅니다. 이 소프트웨어 모델의 Release/Acquire를 장치용 배리어와 동일시하지 않습니다.

## 2. 소유권 획득과 RMW

작업 슬롯이 비어 있을 때 두 작업자가 같은 슬롯을 동시에 획득할 수 없도록 설계합니다. 하나의 compare_exchange가 검사와 갱신을 원자적 RMW로 수행합니다.

```text
Wrong: separate load and store
T0: read false    T1: read false
T0: store true    T1: store true
=> both workers think they own the slot

Correct: compare_exchange(false, true)
Only one RMW succeeds for the initially free slot.
```

예제 1: atomic_claim_single_owner는 두 작업자 중 정확히 하나가 성공하는지 검사합니다.  
예제 2: split_load_store_claim_mutant는 같은 계약을 분리된 load/store로 구현합니다. 실제 모델 검사에서 double claim을 검출합니다.

이 예는 단일 슬롯의 1회 획득입니다. 실제 원형 큐에서 재사용 시 ABA, 세대 번호, 메모리 회수, 정합성을 별도로 설계해야 합니다.

## 3. Reset/Completion 경합과 원자적인 상태 전이

리셋이 active descriptor를 취소하는 과정과 완료 처리기가 동일 descriptor를 소비하는 과정이 경쟁할 수 있습니다. State에는 epoch, active, completed, canceled가 있습니다. Mutex guard 하나에서 epoch 확인과 상태 변경을 수행하여 check-then-act가 분리되지 않도록 합니다.

- 완료 먼저: completed=1, canceled=0, 최종 epoch=1.
- 리셋 먼저: completed=0, canceled=1, 오래된 완료는 무시됩니다.

두 경우의 불변식은 completed+canceled=1이고 active=false입니다. Loom이 탐색한 실행 순서에서 검증합니다. 실제 하드웨어 reset은 전송 중단 및 장치 quiesce 확인, 인터럽트 및 매핑 수명 관리가 별도로 필요합니다.

## 4. 실제 실행 코드

```rust
use loom::{sync::{Arc,Mutex,atomic::{AtomicU32,AtomicBool,Ordering}},thread};

struct Mailbox { payload:AtomicU32, ready:AtomicBool }
fn publication(store_order:Ordering,load_order:Ordering) {
    loom::model(move || {
        let box_=Arc::new(Mailbox{payload:AtomicU32::new(0),ready:AtomicBool::new(false)});
        let producer=box_.clone();
        let worker=thread::spawn(move ||{
            // Data is prepared before the ownership/publication flag.
            producer.payload.store(42,Ordering::Relaxed);
            producer.ready.store(true,store_order);
        });
        // No join before observing the flag: join would introduce another synchronization edge.
        if box_.ready.load(load_order) {
            assert_eq!(box_.payload.load(Ordering::Relaxed),42,"stale published payload");
        }
        worker.join().unwrap();
    });
}
#[test]
fn release_acquire_publication() { publication(Ordering::Release,Ordering::Acquire); }
#[test]
#[should_panic(expected="stale published payload")]
fn relaxed_publication_mutant() { publication(Ordering::Relaxed,Ordering::Relaxed); }

fn claims(atomic_rmw:bool) {
    loom::model(move ||{
        let slot=Arc::new(AtomicBool::new(false));
        let count=Arc::new(AtomicU32::new(0));
        let mut threads=Vec::new();
        for _ in 0..2 {
            let(s,c)=(slot.clone(),count.clone());
            threads.push(thread::spawn(move ||{
                let acquired=if atomic_rmw {
                    s.compare_exchange(false,true,Ordering::AcqRel,Ordering::Acquire).is_ok()
                } else if !s.load(Ordering::Acquire) {
                    // Deliberate bug: another worker may also see false before either store.
                    s.store(true,Ordering::Release);true
                } else {false};
                if acquired {c.fetch_add(1,Ordering::Relaxed);}
            }));
        }
        for t in threads {t.join().unwrap();}
        assert_eq!(count.load(Ordering::Relaxed),1,"double claim");
    });
}
#[test]
fn atomic_claim_single_owner(){claims(true);}
#[test]
#[should_panic(expected="double claim")]
fn split_load_store_claim_mutant(){claims(false);}

#[test]
fn reset_and_completion_are_serialized(){
    loom::model(||{
        #[derive(Default)]
        struct State{epoch:u32,active:bool,completed:u32,canceled:u32}
        let state=Arc::new(Mutex::new(State{active:true,..State::default()}));
        let other=state.clone();
        let worker=thread::spawn(move||{
            let mut s=other.lock().unwrap();
            // Completion ticket carries epoch 0. The check and consume occur under one lock.
            if s.epoch==0 && s.active {s.active=false;s.completed+=1;}
        });
        {
            let mut s=state.lock().unwrap();
            if s.active{s.active=false;s.canceled+=1;}
            s.epoch+=1;
        }
        worker.join().unwrap();
        let s=state.lock().unwrap();
        assert!(!s.active);
        assert_eq!(s.epoch,1);
        assert_eq!(s.completed+s.canceled,1);
    });
}
```

model 클로저 내부에서 Loom의 atomic, Arc, Mutex, thread를 사용합니다. std의 일반 동기화 타입을 그대로 사용하면 Loom이 그 동작을 관찰하지 못하므로 모델에서는 일관되게 Loom 타입을 사용합니다. join은 스레드가 종료한 뒤의 동기화를 제공하므로 publication 검사의 flag 관측 전에 join하지 않습니다.

의도적으로 잘못된 두 테스트의 `#[should_panic(expected = "...")]`는 아무 오류나 성공으로 처리하지 않습니다. 지정된 assertion 메시지가 포함된 panic이어야 성공입니다.

## 5. 재현과 관측 결과

Cargo.lock을 실제 검증한 해시 그대로 보존합니다. 최초 실행에는 crates.io 의존성 다운로드가 필요합니다.

```bash
cargo test --locked --test ordering -- --nocapture --test-threads=1
cargo test --locked --release --test ordering -- --test-threads=1
cargo clippy --locked --all-targets -- -D warnings
```

2026-12-25 Ubuntu 24.04 x86-64에서 Debug 5/5, Release 5/5, Clippy 경고 금지를 통과했습니다. 이 중 3개는 정상 모델이고 2개는 결함 검출 모델입니다. 탐색한 실행의 개수는 로그에 별도로 기록하지 않았으므로 숫자를 주장하지 않습니다.

```text
assertion `left == right` failed: stale published payload
assertion `left == right` failed: double claim
test result: ok. 5 passed; 0 failed
```

실무에서는 실제 코드의 동기화 추상화를 동일한 모델에 연결해야 합니다. 위 예는 별도로 작성한 교육용 모델입니다. 모델의 성공이 다른 구현이나 전체 제품의 무결함을 증명하지 않습니다.

## 참고 자료

- [Loom 0.7.2 공식 문서](https://docs.rs/loom/0.7.2/loom/) — 탐색 방식 및 제한
- [Rust Atomic Ordering](https://doc.rust-lang.org/std/sync/atomic/enum.Ordering.html)
- [Rust Mutex](https://doc.rust-lang.org/std/sync/struct.Mutex.html)
