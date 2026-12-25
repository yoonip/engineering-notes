# 명시적 AnTT 명세와 수동 증명

[전체 목차](../README.md) · [실행 소스](src/main.rt) · [검증 기록](../VALIDATION.md)

## 30. 별도 명세 함수로 최댓값 정의

실행 코드가 비교와 분기를 수행하고 specs.larger는 논리에서 별도로 결과를 정의합니다. 자동 tactic 대신 분기별 증명 값을 구성해 반환 계약을 입증합니다.

```rust
#[total]
fn maximum(a: u8, b: u8) -> u8
    ensures { result ≡ specs.larger a b }
{
    if a < b { b } else { a }
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `maximum(1, 7) == 7`
- `maximum(7, 1) == 7`
- `maximum(0, 0) == 0`

실무 적용: 알고리즘 구현과 독립 참조 명세를 분리하는 검증 방식입니다.

## 31. 정확한 항등 함수와 수동 refl

항등 함수의 사후 조건은 입력값과 결과값이 같다는 등식입니다. 증명에서 refl은 양변이 정의상 같은 경우의 반사성 증거입니다.

```rust
#[total]
fn identity(value: u16) -> u16
    ensures { result ≡ value }
{
    value
}
```

실행 비교식 (main에서 모든 비교를 확인합니다):

- `identity(0) == 0`
- `identity(65535) == 65535`

실무 적용: 변환하지 않아야 하는 필드 또는 통과 경로에서 정보 보존을 확인합니다.

## 독립 논리 명세

```text
from Prim.Native.Nat use ℕ
from native.Bool use ltb
from std.Bool use cond

abbrev pub larger : ℕ → ℕ → ℕ
larger a b = cond (ltb a b) b a
```

## 직접 작성한 증명

```text
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
use Rattle.manual.crate.needs as needs
from std.Logic use inl, inr
from std.Path use refl

pub maximum {𝓁} : needs.maximum-needs {𝓁}
maximum = record { returns = λ known. elim known.if-a-b.branch [ inl way ↦ grind_qf | inr way ↦ grind_qf ] }

pub identity {𝓁} : needs.identity-needs {𝓁}
identity = record { returns = λ _. refl }
```

함수별 needs 레코드의 returns 필드를 작성했습니다. 최대값의 if 분기별 증명은 elim과 grind_qf를 쓰고 항등 함수는 refl을 씁니다. 자동 tactic은 나머지 의무를 해결합니다.
