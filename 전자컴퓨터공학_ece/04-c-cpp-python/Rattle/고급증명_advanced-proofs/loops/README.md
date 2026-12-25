# 반복문 불변식과 종료 측도

[전체 목차](../README.md) · [실행 소스](src/main.rt) · [검증 기록](../VALIDATION.md)

## 32. 상향 카운터의 루프 불변식

index가 limit 이하라는 사실을 반복 전후 유지합니다. measure인 limit-index가 자연수에서 엄격히 감소함으로써 종료를 입증합니다. 결과는 limit와 같습니다.

```rust
#[total]
fn count_up(limit: u8) -> u8
    ensures { result ≡ limit }
{
    let mut index: u8 = 0;
    while index < limit {
        index += 1;
    }
    index
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `count_up(0) == 0`
- `count_up(9) == 9`
- `count_up(255) == 255`

실무 적용: 정해진 개수의 시험을 수행하는 루프의 경계와 종료 조건을 설계합니다. 외부 I/O의 종료는 별도입니다.

## 33. 감소 카운터의 종료 증명

while의 조건은 남은 수가 0보다 큼을 나타냅니다. 반복마다 1을 빼므로 언더플로가 없으며 자연수 측도가 감소합니다. 종료 시 0이라는 명세를 입증합니다.

```rust
#[total]
fn consume_budget(budget: u8) -> u8
    ensures { result ≡ 0 }
{
    let mut remaining = budget;
    while remaining > 0 {
        remaining -= 1;
    }
    remaining
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `consume_budget(0) == 0`
- `consume_budget(7) == 0`
- `consume_budget(255) == 0`

실무 적용: 타임아웃이나 재시도 예산의 논리적 감소를 모델링합니다. 실제 경과 시간 측정은 하지 않습니다.

## 34. 두 상태 변수의 보존 불변식

remaining과 done의 수학적 합이 최초 total과 같다는 불변식을 유지합니다. remaining이 감소하고 done이 증가하며 종료 결과는 total입니다.

```rust
#[total]
fn transfer(total: u8) -> u8
    ensures { result ≡ total }
{
    let mut remaining = total;
    let mut done: u8 = 0;
    while remaining > 0 {
        remaining -= 1;
        done += 1;
    }
    done
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `transfer(0) == 0`
- `transfer(16) == 16`
- `transfer(255) == 255`

실무 적용: 처리한 항목과 남은 항목의 보존 관계를 검증하는 작업 큐의 축소 모델입니다.

## 반복문 불변식 및 종료 측도

```text
from RattleGenerated.Prelude use ThisTarget
mod invariants ⦃this_target : ThisTarget⦄ where

from Prim.Native.Nat use ℕ, ◌+◌, ◌-◌, ◌≤◌
from std.Path use ◌≡◌
from Rattle.loops.crate.given use count_up-given, consume_budget-given, transfer-given

abbrev pub count_up {𝓁} : count_up-given {𝓁, _}
count_up = record {
  loop-index = λ now. now.index ≤ now.limit;
  loop-index-measure = λ now. now.limit - now.index;
}

abbrev pub consume_budget {𝓁} : consume_budget-given {𝓁, _}
consume_budget = record {
  loop-remaining = λ now. now.remaining ≤ now.args.budget;
  loop-remaining-measure = λ now. now.remaining;
}

abbrev pub transfer {𝓁} : transfer-given {𝓁, _}
transfer = record {
  loop-remaining = λ now. now.done + now.remaining ≡ now.args.total;
  loop-remaining-measure = λ now. now.remaining;
}
```

초기 상태, 반복 후 불변식, 루프 종료 조건, 자연수 측도의 감소를 증명하는 구조입니다. 실제 검증은 Bazel의 theorem 및 executable 빌드와 main의 종료 상태를 통해 확인합니다.
