# 44. 외부 완료 보고의 방어적 판정 | Guarded completion contracts

[복구 계약 목차](../README.md) · [실제 검증 기록](../VALIDATION-guarded.md) · [실행 소스](src/main.rt) · [독립 논리 명세](specs/Lib.antt)

## 문제와 계약

앞선 epoch 모형은 호출자가 세대 번호 일치와 길이 제한을 사전에 입증해야 했습니다. 실제 장치 보고에는 잘못된 값이 들어올 수 있으므로 이번 함수는 임의의 u16 입력에 대해 상태 코드를 반환합니다. 별도의 requires 조건 없이 total과 ensures를 사용합니다.

| 판정 | 조건 | 남은 길이 |
|---|---|---|
| 0 | 세대 번호 일치 및 bytes ≤ requested | requested - bytes |
| 1 | 세대 번호 불일치 | requested 그대로 |
| 2 | 세대 번호 일치, bytes > requested | requested 그대로 |

세대 번호가 틀리고 길이도 잘못됐으면 1을 우선 반환합니다. requested는 현재 남은 길이를 나타내며 실제 디스크립터나 큐를 변경하지 않습니다. 요청 값 0도 이 모델에서는 허용합니다.

## 코드 읽기

completion_code는 분기별 상태값을 반환합니다. remaining_after는 유효한 보고에서만 뺄셈을 계산합니다. apply_report는 두 결과를 합성하며 별도의 AnTT 명세에 일치함을 증명합니다. result.1 < requested + 1은 남은 길이가 증가하지 않는다는 추가 보장입니다. 단순한 상한만으로는 정상적인 소비까지 보장하지 않으므로 정확한 반환값의 등식도 명세합니다.

```rust
// Unlike the prior precondition-only completion example, these functions
// accept arbitrary u16 values from a report. They return a status, not panic.
// 0 = accepted; 1 = stale generation; 2 = length exceeds request.

#[total]
fn completion_code(active_epoch: u16, report_epoch: u16, requested: u16, bytes: u16) -> u8
    ensures { result ≡ specs.code active_epoch report_epoch requested bytes }
    ensures { result < 3 }
{
    if report_epoch < active_epoch {
        1
    } else if active_epoch < report_epoch {
        1
    } else if requested < bytes {
        2
    } else {
        0
    }
}

// A rejected report preserves all remaining bytes. Accepted reports subtract
// only after both generation and length have been checked.
#[total]
fn remaining_after(active_epoch: u16, report_epoch: u16, requested: u16, bytes: u16) -> u16
    ensures { result ≡ specs.remaining active_epoch report_epoch requested bytes }
    ensures { result < requested + 1 }
{
    if report_epoch < active_epoch {
        requested
    } else if active_epoch < report_epoch {
        requested
    } else if requested < bytes {
        requested
    } else {
        requested - bytes
    }
}

#[total]
fn apply_report(active_epoch: u16, report_epoch: u16, requested: u16, bytes: u16) -> (u8, u16)
    ensures { result.0 ≡ specs.code active_epoch report_epoch requested bytes }
    ensures { result.1 ≡ specs.remaining active_epoch report_epoch requested bytes }
    ensures { result.1 < requested + 1 }
{
    (completion_code(active_epoch, report_epoch, requested, bytes),
     remaining_after(active_epoch, report_epoch, requested, bytes))
}

#[total]
fn main() -> u8 {
    if apply_report(7, 7, 64, 32).0 == 0
        && apply_report(7, 7, 64, 32).1 == 32
        && apply_report(7, 6, 64, 32).0 == 1
        && apply_report(7, 6, 64, 32).1 == 64
        && apply_report(7, 8, 64, 32).0 == 1
        && apply_report(7, 8, 64, 32).1 == 64
        && apply_report(7, 7, 64, 65).0 == 2
        && apply_report(7, 7, 64, 65).1 == 64
        && apply_report(65535, 65535, 65535, 65535).1 == 0
        && apply_report(0, 0, 0, 0).0 == 0
        && apply_report(0, 1, 0, 1).0 == 1
    { 0 } else { 1 }
}
```

## 독립 명세

```text
from Prim.Native.Nat use ℕ, ◌-◌
from native.Bool use ltb
from std.Bool use cond

abbrev pub code : ℕ → ℕ → ℕ → ℕ → ℕ
code active report requested bytes =
    cond (ltb report active) 1
    (cond (ltb active report) 1 (cond (ltb requested bytes) 2 0))

abbrev pub remaining : ℕ → ℕ → ℕ → ℕ → ℕ
remaining active report requested bytes =
    cond (ltb report active) requested
    (cond (ltb active report) requested
    (cond (ltb requested bytes) requested (requested - bytes)))
```

## 실행 예제

| active, report, requested, bytes | 비교한 결과 |
|---|---|
| 7,7,64,32 | (0,32) |
| 7,6,64,32 | (1,64) |
| 7,8,64,32 | (1,64) |
| 7,7,64,65 | (2,64) |
| 65535,65535,65535,65535 | remaining=0 |
| 0,0,0,0 | status=0 |
| 0,1,0,1 | status=1 |

main의 11개 비교식을 실제 실행했습니다. 정상 구현은 증명 활성화 빌드와 실행을 통과했습니다. 정상 분기의 requested - bytes를 requested로 바꾼 변이는 remaining_after의 returns 목표가 성립하지 않아 증명 단계에서 거절됐습니다. 정상 보고가 실제 소비를 유발하는지까지 명세하는 이유입니다.

실제 장치에서는 보고의 출처, 중복·재전송, outstanding 요청의 식별, 실제 DMA 완료와 메모리 배리어 및 리셋 정지 여부가 별도입니다. 이 함수는 순수 값 모델입니다.

## English

A total, precondition-free completion-report validator classifies arbitrary 16-bit generation and length inputs. Rejected reports preserve the remaining count; valid reports subtract the received count. Proof-enabled compilation, eleven concrete comparisons and rejection of a deliberately incorrect subtraction implementation were observed.
