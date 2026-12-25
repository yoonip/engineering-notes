# 수치 연산의 계약과 버퍼 산술

[전체 목차](../README.md) · [실행 소스](src/main.rt) · [검증 기록](../VALIDATION-20261225-2.md)

## 16. 정수 합과 다단계 범위

세 자연수의 수학적 합이 256 미만이라는 조건이면 중간 합도 u8에 표현됩니다. 사전 조건은 호출자가 입증하고 사후 조건은 함수 구현이 입증합니다.

```rust
#[total]
fn sum_three(a: u8, b: u8, c: u8) -> u8
    requires { a + b + c < 256 }
    ensures { result ≡ a + b + c }
{
    a + b + c
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `sum_three(1, 2, 3) == 6`
- `sum_three(255, 0, 0) == 255`
- `sum_three(100, 100, 55) == 255`

실무 적용: 복합 바이트 오프셋과 길이 계산의 중간 오버플로를 막는 순수 모델입니다.

## 17. 넓은 누산 후 안전한 좁히기

u8 입력을 u16으로 확장하여 합을 계산합니다. 좁히는 단계의 안전성은 수학적 범위 조건에서 나옵니다.

```rust
#[total]
fn add_wide(a: u8, b: u8) -> u16
    ensures { result ≡ a + b }
{
    (a as u16) + (b as u16)
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `add_wide(0, 0) == 0`
- `add_wide(255, 255) == 510`

실무 적용: 중간 자료형과 결과 레지스터의 폭을 분리하여 계산할 때 적용합니다.

## 18. 곱셈과 고정 폭

곱셈은 덧셈과 마찬가지로 결과가 대상 정수 폭을 넘지 않는다는 의무가 생깁니다. 여기서는 상수 배율과 입력 제한을 사용합니다.

```rust
#[total]
fn bytes4(count: u16) -> u16
    requires { count < 16384 }
    ensures { result ≡ count * 4 }
{
    count * 4
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `bytes4(0) == 0`
- `bytes4(17) == 68`
- `bytes4(16383) == 65532`

실무 적용: 고정 크기 레코드 수를 바이트 수로 변환하는 산술 모델입니다.

## 19. 나머지를 빼는 정렬 내림

주소를 4바이트 경계로 내릴 때 나머지를 빼면 입력보다 큰 주소를 만들지 않습니다. 자연수 나머지와 뺄셈을 명세에 적습니다.

```rust
#[total]
fn down4(x: u32) -> u32
    ensures { result ≡ x - (x % 4) }
{
    x - (x % 4)
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `down4(0) == 0`
- `down4(7) == 4`
- `down4(4294967295) == 4294967292`

실무 적용: 레지스터 접근 정렬을 분석하는 값 모델이며 실제 정렬된 메모리 접근은 수행하지 않습니다.

## 20. 분모와 몫·나머지

두 결과를 튜플로 반환합니다. 분모가 양수라는 계약이 0 나눗셈을 제외하며 두 성분 각각의 수학적 의미를 지정합니다.

```rust
#[total]
fn quotient_and_remainder(n: u32, d: u32) -> (u32, u32)
    requires { 0 < d }
    ensures { result.0 ≡ n / d }
    ensures { result.1 ≡ n % d }
{
    (n / d, n % d)
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `quotient_and_remainder(19, 4).0 == 4`
- `quotient_and_remainder(19, 4).1 == 3`
- `quotient_and_remainder(0, 1).1 == 0`

실무 적용: 블록 단위 분할과 마지막 부분 블록의 길이를 계산할 수 있습니다.

## 21. 범위 검사와 단락 분기

offset이 용량을 넘으면 먼저 false를 반환합니다. 그렇지 않은 분기에서만 capacity-offset을 계산합니다. 사후 조건은 수학적 합을 비교하는 독립 명세입니다.

```rust
#[total]
fn fits(offset: u32, size: u32, capacity: u32) -> bool
    ensures { result ≡ specs.fits offset size capacity }
{
    if offset > capacity {
        false
    } else {
        size <= capacity - offset
    }
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `fits(4, 12, 16)`
- `!fits(4294967295, 1, 4294967295)`
- `!fits(9, 0, 8)`

실무 적용: DMA 제출 전 주소와 길이를 검사할 수 있는 작은 순수 함수입니다. 실제 매핑·IOMMU는 검증 범위 밖입니다.

## 22. 두 값의 절대 차이

작은 값을 큰 값에서 빼도록 분기하여 unsigned 언더플로를 피합니다. 명세는 큰 값에서 작은 값을 뺀 결과를 별도 조건식으로 정의합니다.

```rust
#[total]
fn distance(a: u32, b: u32) -> u32
    ensures { result ≡ specs.distance a b }
{
    if a < b { b - a } else { a - b }
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `distance(3, 9) == 6`
- `distance(9, 3) == 6`
- `distance(0, 4294967295) == 4294967295`

실무 적용: 두 측정값의 절대 차이를 정수로 계산하는 참조 모델입니다.

## 23. 상한 제한의 완전한 함수 명세

단순히 반환값이 상한 이하라는 조건보다 반환값이 두 값의 최솟값과 정확히 같다는 명세가 더 강합니다.

```rust
#[total]
fn clamp(value: u8, limit: u8) -> u8
    ensures { result ≡ specs.minimum value limit }
{
    if value < limit { value } else { limit }
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `clamp(3, 8) == 3`
- `clamp(10, 8) == 8`
- `clamp(255, 0) == 0`

실무 적용: 측정 보고값의 클램프 정책을 구현하며 실제 하드웨어의 제어 안정성을 증명하지는 않습니다.

## 독립 논리 명세

```text
from Prim.Native.Nat use ℕ, ◌+◌, ◌-◌
from native.Bool use ltb
from std.Bool use Bool, cond

abbrev pub fits : ℕ → ℕ → ℕ → Bool
fits offset size capacity = ltb (offset + size) (capacity + 1)

abbrev pub distance : ℕ → ℕ → ℕ
distance a b = cond (ltb a b) (b - a) (a - b)

abbrev pub minimum : ℕ → ℕ → ℕ
minimum a b = cond (ltb a b) a b
```
