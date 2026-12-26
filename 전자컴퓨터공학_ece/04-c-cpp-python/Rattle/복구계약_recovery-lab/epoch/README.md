# 42. Reset 이후 오래된 완료를 분리하는 선형 상태 모델

[복구 계약 전체](../README.md) · [실행 소스](src/main.rt) · [증명 설정](proofs/Lib.antt)

## 문제

리셋이나 취소 후 이전 요청과 새 요청의 슬롯 번호가 같더라도 같은 요청이라고 처리해서는 안 됩니다. 이 모델은 하나의 선형 session에 generation을 부여하고, 취소할 때 generation을 증가시킵니다.

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Pending: submit
    Pending --> Idle: complete matching generation
    Pending --> Idle: cancel and increase generation
    Idle --> [*]: finish
```

Idle과 Pending은 Copy 또는 Drop을 도출하지 않은 선형 타입입니다. submit은 Idle 값을 소비하고 Pending 값을 만듭니다. complete와 cancel은 Pending 값을 소비합니다. 타입 상태를 소유한 단일 검증 실행에서 이미 소비한 값을 재사용하지 못하게 합니다. 전역 장치 ID 할당기, 악성 중복 티켓, 여러 thread/device의 실제 접근을 막는 물리 자원은 아닙니다.

complete에는 report_epoch ≡ pending.0과 bytes ≤ pending.1이 명시됩니다. cancel은 generation < 65535를 요구하며 한 단계 증가시킵니다. 따라서 이 모델은 generation wrap을 허용하지 않습니다. 최댓값에서의 복구 정책은 별도 설계가 필요합니다.

## 실행한 사례

| 입력 (generation, 취소할 길이, 새 길이, 완료 길이) | 결과 |
|---|---|
| (0,64,32,32) | (1,32) |
| (65534,1,65535,0) | (65535,0) |
| (42,7,9,5) | 완료 길이 5 |

첫 두 경우에는 각 튜플의 두 성분을 비교하고 마지막 경우에는 부분 완료 길이를 비교하므로 총 다섯 비교식입니다. recovery의 반환 관계는 조건을 만족하는 입력에 대해 별도 형식 증명했습니다.

## 고의 결함 검출

cancel의 반환 값을 generation+1이 아니라 generation으로 바꾸었습니다. 실제 증명기는 cancel의 returns 목표가 성립하지 않는다고 보고 빌드를 거절했습니다. 이는 reset 후의 세대 구분이 사라지는 변경을 정적 계약이 발견한다는 증거입니다.

이 모형의 complete는 stale epoch를 런타임에서 받아 거절하는 구현이 아니라, 호출자가 해당 사전 조건을 증명해야 하는 구현입니다. 실제 하드웨어의 quiesce와 이전 전송의 중단은 이 계약만으로 보장하지 않습니다.

```rust
use core::marker::Model;

// This is one linear session, not a global allocator.
struct Idle { generation: u16 }
struct Pending { generation: u16, length: u16 }

impl Model for Idle {
    ghost Value = { ℕ };
    ghost Idle = { λ generation. generation };
}
impl Model for Pending {
    ghost Value = { ℕ × ℕ };
    ghost Pending = { λ generation length. (generation, length) };
}

#[total]
fn new(generation: u16) -> Idle
    ensures { result ≡ generation }
{
    Idle { generation }
}

#[total]
fn submit(idle: Idle, length: u16) -> Pending
    requires { 0 < length }
    ensures { result ≡ (idle, length) }
{
    let Idle { generation } = idle;
    Pending { generation, length }
}

// Normal completion is allowed only for a matching epoch and bounded byte count.
#[total]
fn complete(pending: Pending, report_epoch: u16, bytes: u16) -> (Idle, u16)
    requires { report_epoch ≡ pending.0 }
    requires { bytes < pending.1 + 1 }
    ensures { result ≡ (pending.0, bytes) }
{
    let Pending { generation, length: _ } = pending;
    (Idle { generation }, bytes)
}

// Logical cancellation only: a real device must be quiesced first.
#[total]
fn cancel(pending: Pending) -> Idle
    requires { pending.0 < 65535 }
    ensures { result ≡ pending.0 + 1 }
{
    let Pending { generation, length: _ } = pending;
    Idle { generation: generation + 1 }
}

#[total]
fn finish(idle: Idle) -> u16
    ensures { result ≡ idle }
{
    let Idle { generation } = idle;
    generation
}

#[total]
fn recovery(epoch: u16, first: u16, second: u16, bytes: u16) -> (u16, u16)
    requires { epoch < 65535 }
    requires { 0 < first }
    requires { 0 < second }
    requires { bytes < second + 1 }
    ensures { result ≡ (epoch + 1, bytes) }
{
    let old = submit(new(epoch), first);
    let idle = cancel(old);
    let active = submit(idle, second);
    let (idle, transferred) = complete(active, epoch + 1, bytes);
    (finish(idle), transferred)
}

#[total]
fn main() -> u8 {
    if recovery(0, 64, 32, 32).0 == 1
        && recovery(0, 64, 32, 32).1 == 32
        && recovery(65534, 1, 65535, 0).0 == 65535
        && recovery(65534, 1, 65535, 0).1 == 0
        && recovery(42, 7, 9, 5).1 == 5
    { 0 } else { 1 }
}
```
