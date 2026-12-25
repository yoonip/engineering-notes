# 40. DMA 버퍼 소유권 수명 주기의 형식 계약

[고급 증명 전체](../README.md) · [실제 검증 결과](../VALIDATION-20261225-2.md)

이 예제는 순수 소프트웨어 수준의 버퍼 토큰입니다. 실제 DMA 주소, cache clean/invalidate, IOMMU, MMIO 및 장치가 메모리에 쓰는 행위는 모델링하지 않습니다. 각 상태를 선형 타입으로 분리하고 ID와 길이의 수학적 관계를 명시합니다.

| 전이 | 입력 → 출력 | 계약 |
|---|---|---|
| acquire | ID → Free | ID 보존 |
| submit | Free → InFlight | 양수 길이, ID와 요청 길이 보존 |
| complete | InFlight → Complete | 완료 길이 ≤ 요청 길이 |
| reclaim | Complete → (Free, 길이) | 동일 ID와 완료 길이 |
| release | Free → ID | 소유값 소비 |

같은 선형 토큰을 복제해 다시 제출하지 못하도록 상태 전이 API가 값을 소비합니다. 독립적으로 같은 ID를 acquire하는 일까지 금지하는 전역 할당기나 실제 동시성 규칙은 이 예제의 범위가 아닙니다.

런타임 비교에는 완전 완료 (7,64,64), 부분 완료 (255,65535,17), 0바이트 완료 (0,1,0)가 들어갑니다. roundtrip의 사전 조건을 충족하는 입력에 대한 결과 관계를 별도로 형식 증명합니다.

```rust
use core::marker::Model;

// 서로 다른 타입은 동일한 버퍼가 어떤 단계에 있는지 표현합니다.
struct Free { id: u8 }
struct InFlight { id: u8, requested: u16 }
struct Complete { id: u8, transferred: u16 }

impl Model for Free {
    ghost Value = { ℕ };
    ghost Free = { λ id. id };
}
impl Model for InFlight {
    ghost Value = { ℕ × ℕ };
    ghost InFlight = { λ id requested. (id, requested) };
}
impl Model for Complete {
    ghost Value = { ℕ × ℕ };
    ghost Complete = { λ id transferred. (id, transferred) };
}

#[total]
fn acquire(id: u8) -> Free
    ensures { result ≡ id }
{
    Free { id }
}

// 요청은 free 소유권을 소비합니다. 0바이트 요청은 이 계약에서 제외합니다.
#[total]
fn submit(free: Free, requested: u16) -> InFlight
    requires { 0 < requested }
    ensures { result ≡ (free, requested) }
{
    let Free { id } = free;
    InFlight { id, requested }
}

// 완료된 길이는 요청 길이를 초과할 수 없습니다.
#[total]
fn complete(active: InFlight, transferred: u16) -> Complete
    requires { transferred < active.1 + 1 }
    ensures { result ≡ (active.0, transferred) }
{
    let InFlight { id, requested: _ } = active;
    Complete { id, transferred }
}

#[total]
fn reclaim(done: Complete) -> (Free, u16)
    ensures { result ≡ done }
{
    let Complete { id, transferred } = done;
    (Free { id }, transferred)
}

#[total]
fn release(free: Free) -> u8
    ensures { result ≡ free }
{
    let Free { id } = free;
    id
}

#[total]
fn roundtrip(id: u8, requested: u16, transferred: u16) -> (u8, u16)
    requires { 0 < requested }
    requires { transferred < requested + 1 }
    ensures { result ≡ (id, transferred) }
{
    let active = submit(acquire(id), requested);
    let done = complete(active, transferred);
    let (free, received) = reclaim(done);
    (release(free), received)
}

#[total]
fn main() -> u8 {
    if roundtrip(7, 64, 64).0 == 7
        && roundtrip(7, 64, 64).1 == 64
        && roundtrip(255, 65535, 17).0 == 255
        && roundtrip(255, 65535, 17).1 == 17
        && roundtrip(0, 1, 0).1 == 0
    { 0 } else { 1 }
}
```

[실행 소스](src/main.rt) · [증명 설정](proofs/Lib.antt)
