# 41. 크레딧 기반 디스크립터 자원 보존

[복구 계약 전체](../README.md) · [실행 소스](src/main.rt) · [증명 설정](proofs/Lib.antt)

## 개념

큐에는 유한한 디스크립터 슬롯이 있습니다. reserve가 필요한 개수를 차감하고 release가 완료한 슬롯을 돌려줄 때 used가 capacity를 넘거나 음수가 되어서는 안 됩니다. 크레딧 수만 보존하는 모델이며 각 디스크립터의 정체성과 완료 순서는 별도로 다룹니다.

Credits의 ghost bounded 필드로 used < capacity + 1이라는 수학적 조건을 둡니다. 자연수에서 이는 used ≤ capacity입니다. Model은 실행 구조체를 논리 튜플 (capacity, used)로 해석합니다. ghost 필드가 별도 실행 메모리를 소비한다는 의미는 아닙니다.

| 메서드 | 사전 조건 | 사후 조건 |
|---|---|---|
| new(cap) | u16 입력 | (cap, 0) |
| reserve(count) | old.used + count ≤ old.capacity | capacity 유지, used 증가 |
| release(count) | count ≤ old.used | capacity 유지, used 감소 |
| remaining() | 타입 불변식 | capacity - used |
| reset() | 논리적 상태 초기화 | capacity 유지, used=0 |

Rattle의 사전 조건은 검증된 호출자가 입증해야 하는 계약입니다. 외부 장치 값에 대해 자동으로 런타임에서 에러를 반환하는 방어적 API가 아닙니다. 실제 장치 경계에서는 입력 검사가 추가로 필요합니다.

## 실제 예제

| 입력 | 결과 |
|---|---|
| capacity=8, reserve=3,4, release=2 | 남은 크레딧 3 |
| capacity=0, reserve=0,0, release=0 | 0 |
| capacity=65535, reserve=65534,1, release=1 | 1 |
| capacity=8, used=8, reset | 8 |
| capacity=65535, used=65535, reset | 65535 |

위 다섯 비교식은 실제 main에 들어 있습니다. exercise 및 recovered는 각 메서드의 계약을 이용하여 여러 상태 변경을 합성합니다.

## 오류 주입

정상 release에서 self.used -= count 대신 self.used = 0으로 바꾼 경우, 현재 사용량보다 작은 반환량을 처리했을 때 나머지 사용 크레딧까지 사라집니다. 실제 변이 빌드는 impl-Credits-release의 returns 목표를 증명하지 못해 거절됐습니다. 이 반례는 단순 상한 불변식만으로는 부분 반환의 정확성을 보장하지 못하며, old/new 관계를 함께 명세해야 하는 이유를 보여 줍니다.

```rust
use core::marker::Model;

// A bounded count of descriptors, independent of physical DMA.
#[derive(Drop)]
#[total]
struct Credits {
    capacity: u16,
    used: u16,
    ghost bounded: { used < capacity + 1 },
}

impl Model for Credits {
    ghost Value = { ℕ × ℕ };
    ghost Credits = { λ capacity used. (capacity, used) };
}

impl Credits {
    #[total]
    fn new(capacity: u16) -> Credits
        ensures { result ≡ (capacity, 0) }
    {
        Credits { capacity, used: 0 }
    }

    #[total]
    fn reserve(&mut self, count: u16)
        requires { self.old.1 + count < self.old.0 + 1 }
        ensures { self.new ≡ (self.old.0, self.old.1 + count) }
    {
        self.used += count;
    }

    #[total]
    fn release(&mut self, count: u16)
        requires { count < self.old.1 + 1 }
        ensures { self.new ≡ (self.old.0, self.old.1 - count) }
    {
        self.used -= count;
    }

    #[total]
    fn remaining(&self) -> u16
        ensures { result ≡ self.now.0 - self.now.1 }
    {
        self.capacity - self.used
    }

    #[total]
    fn reset(&mut self)
        ensures { self.new ≡ (self.old.0, 0) }
    {
        self.used = 0;
    }
}

#[total]
fn exercise(cap: u16, a: u16, b: u16, released: u16) -> u16
    requires { a + b < cap + 1 }
    requires { released < a + b + 1 }
    ensures { result ≡ cap - (a + b - released) }
{
    let mut credits = Credits::new(cap);
    credits.reserve(a);
    credits.reserve(b);
    credits.release(released);
    credits.remaining()
}

#[total]
fn recovered(cap: u16, used: u16) -> u16
    requires { used < cap + 1 }
    ensures { result ≡ cap }
{
    let mut credits = Credits::new(cap);
    credits.reserve(used);
    credits.reset();
    credits.remaining()
}

#[total]
fn main() -> u8 {
    if exercise(8, 3, 4, 2) == 3
        && exercise(0, 0, 0, 0) == 0
        && exercise(65535, 65534, 1, 1) == 1
        && recovered(8, 8) == 8
        && recovered(65535, 65535) == 65535
    { 0 } else { 1 }
}
```
