# DMA 범위 분할과 순환 큐 산술의 형식 명세

[고급 증명 전체](../README.md) · [실제 검증 결과](../VALIDATION-20261225-2.md)

[실행 코드](src/main.rt) · [논리 명세](specs/Lib.antt)

## 37. DMA 복합 범위의 분할

입력의 base, first, second, capacity는 바이트 단위의 추상 값입니다. 세 값을 수학적으로 더한 결과가 capacity 이하임을 사전 조건으로 요구하므로, 중간 계산과 마지막 끝 주소가 u32에 표현될 수 있습니다. 실제 구현은 중간 끝 위치를 한 번 계산하고 다음 길이를 더합니다. 정상 사례 (4,8,4,16)는 중간 12, 최종 16을 반환합니다. u32 최댓값 근처 (4294967294,1,0,4294967295)에서도 최종 끝이 정확히 표현됩니다. PCIe BAR나 IOMMU의 실제 매핑은 이 모델의 범위가 아닙니다.

## 38. 순환 큐의 커서 전이

index가 capacity 미만이고 capacity가 양수인 상태만 허용합니다. 다음 위치는 capacity에 도달하면 0으로 돌아갑니다. `ensures`는 독립 명세와 결과의 동일성, 그리고 결과의 유효 범위를 모두 요구합니다. 길이 1, 255에서 증가하는 경우, 255에서 랩하는 경우를 검사합니다. 인덱스 하나의 유효성이 동시성·실제 큐 안전성을 보장하지는 않습니다.

## 39. 순환 큐의 점유 개수

head와 tail이 각각 용량 안에 있음을 사전 조건으로 요구합니다. 이 모형은 빈 슬롯을 하나 유지하는 원형 큐의 거리 모델입니다. head=tail이면 비어 있음을 뜻하며, full-capacity 링의 별도 full 플래그는 다루지 않습니다. (3,3,8), (3,6,8), (6,2,8)에서 각각 0,3,4를 비교합니다. 범위 계산과 기능적 명세를 별도로 증명하며, 하드웨어의 소유권 전환 및 메모리 순서는 별도 계약입니다.

## 전체 실행 코드

```rust
// Region partition: a compound DMA range, not a device address mapping.
#[total]
fn split_range(base: u32, first: u32, second: u32, capacity: u32) -> (u32, u32)
    requires { base + first + second < capacity + 1 }
    ensures { result.0 ≡ base + first }
    ensures { result.1 ≡ base + first + second }
    ensures { result.1 < capacity + 1 }
{
    let middle = base + first;
    (middle, middle + second)
}

#[total]
fn advance(index: u8, capacity: u8) -> u8
    requires { 0 < capacity }
    requires { index < capacity }
    ensures { result ≡ specs.next index capacity }
    ensures { result < capacity }
{
    let next = index + 1;
    if next == capacity { 0 } else { next }
}

#[total]
fn occupied(head: u8, tail: u8, capacity: u8) -> u8
    requires { 0 < capacity }
    requires { head < capacity }
    requires { tail < capacity }
    ensures { result ≡ specs.distance head tail capacity }
    ensures { result < capacity }
{
    if tail >= head { tail - head } else { capacity - head + tail }
}

#[total]
fn main() -> u8 {
    if split_range(4, 8, 4, 16).0 == 12
        && split_range(4, 8, 4, 16).1 == 16
        && split_range(4294967294, 1, 0, 4294967295).1 == 4294967295
        && advance(0, 1) == 0
        && advance(253, 255) == 254
        && advance(254, 255) == 0
        && occupied(3, 3, 8) == 0
        && occupied(3, 6, 8) == 3
        && occupied(6, 2, 8) == 4
    { 0 } else { 1 }
}
```

## AnTT 독립 명세

```text
from Prim.Native.Nat use ℕ, ◌+◌, ◌-◌
from native.Bool use ltb
from std.Bool use cond

abbrev pub next : ℕ → ℕ → ℕ
next index capacity = cond (ltb (index + 1) capacity) (index + 1) 0

abbrev pub distance : ℕ → ℕ → ℕ → ℕ
distance head tail capacity = cond (ltb tail head) (capacity - head + tail) (tail - head)
```
