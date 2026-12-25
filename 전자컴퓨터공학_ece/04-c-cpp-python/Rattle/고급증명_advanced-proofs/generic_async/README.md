# Trait의 논리 모델과 조건부 종료 계약

[전체 목차](../README.md) · [실행 소스](src/main.rt) · [검증 기록](../VALIDATION-20261225-2.md)

## 35. Trait의 논리 값과 일반화된 조회

trait은 구현이 충족해야 하는 메서드 및 계약을 제공하며 ghost value는 각 타입의 논리 값과 반환값의 관계를 정의합니다. 일반화된 호출자는 구현의 계약을 사용합니다.

```rust
use core::marker::Model;

trait Reading {
    ghost value: { Self → ℕ };
    fn read(&self) -> u8
        ensures { result ≡ value self.now };
}

#[derive(Drop)]
#[total]
struct Sample { value: u8 }

impl Model for Sample {
    ghost Value = { ℕ };
    ghost Sample = { λ value. value };
}

impl Reading for Sample {
    ghost value = { λ x. x };
    #[total]
    fn read(&self) -> u8 {
        self.value
    }
}

fn read_generic<T: Reading>(sample: &T) -> u8
    ensures { result ≡ T-Reading.value sample.now }
    total_if { T-Reading.read-total_if this-call sample }
    panics_only_if { T-Reading.read-allows this-call sample panic }
{
    sample.read()
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `read_generic(&Sample { value: 7 }) == 7`
- `read_generic(&Sample { value: 255 }) == 255`

실무 적용: 여러 가상 장치 구현에서 동일한 read API의 명세를 활용하는 방법입니다.

Trait 선언에서는 기능적 사후 조건을 정의하고, 각 구현이 종료와 panic 조건을 선언합니다. 일반화된 호출 함수는 호출 대상의 조건을 그대로 명세에 전달합니다. 실행 예제는 동일한 타입의 두 값에서 확인합니다.
