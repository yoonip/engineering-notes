# 43. 복합 버퍼 분할과 연속 소비의 끝 주소 보존

[복구 계약 전체](../README.md) · [실행 소스](src/main.rt) · [증명 설정](proofs/Lib.antt)

## 문제

헤더, 본문, 트레일러가 있는 데이터 구조를 해석할 때 각 단계의 끝 주소가 올바르며 최종 범위를 벗어나지 않아야 합니다. DMA descriptor를 여러 chunk로 소비할 때는 현재 offset이 증가하면서 remaining이 감소하지만, 전체의 exclusive end가 변하지 않는 것이 중요한 보존 관계입니다.

```text
base             payload          trailer          end
 |----header---->|------body----->|------tail------>|
                                                    <= capacity
start ----------- remaining -----------------------> end
    +chunk -> next -------- remaining-chunk -------> same end
```

partition은 base + header + body + tail ≤ capacity를 사전 조건으로 사용합니다. 모든 입력은 u32의 자연수 모델이므로 각 중간 합이 최종 합보다 커지지 않으며 해당 범위를 넘지 않습니다.

advance_window는 start + remaining ≤ capacity 및 chunk ≤ remaining을 요구합니다. 결과는 (start+chunk, remaining-chunk)이며 두 성분의 합이 원래 exclusive end와 같다는 계약을 둡니다. drain_two는 advance_window를 두 번 호출하고 합성 결과 및 끝 보존 관계를 명세합니다.

## 실제 실행 예제

| 입력 | 비교한 결과 |
|---|---|
| partition(0,32,64,4,100) | (32,96,100) |
| partition(4294967294,1,0,0,4294967295) | end=4294967295 |
| drain_two(10,20,4,16,30) | (30,0) |
| drain_two(4294967294,1,0,1,4294967295) | start=4294967295 |
| drain_two(0,0,0,0,0) | remaining=0 |

main의 여덟 비교식이 모두 성립하여 정상 실행이 종료 코드 0으로 끝났습니다. 정상 함수의 사전·사후 조건은 증명 활성 빌드에서도 통과했습니다.

## 부정 검사와 재검증

advance_window의 실제 반환값을 (start,remaining)으로 바꾸려는 mutation 스크립트는 원문 문자열이 함수 본문 및 ensures 안에 각각 있어 변경 대상의 개수 assertion에서 중단됐습니다. 최초 실행에서는 거절 여부를 확인하지 못했습니다. 후속 실행에서는 본문 한 줄과 닫는 괄호까지 포함해 변경 위치를 유일하게 선택했습니다. 실제 advance_window의 returns 목표에서 증명 거절을 관측했고 정상 코드도 재증명·실행에 성공했습니다. [후속 검증 기록](../VALIDATION-guarded.md)을 참고합니다.

이 모형은 버퍼의 수학적 오프셋과 길이만 다룹니다. 실제 포인터의 provenance, alias, 메모리 할당, 주소 매핑, 보안 권한 및 동시성은 추가 조건이 필요합니다.

```rust
// Splitting one bounded buffer into adjacent intervals.
// Offsets are abstract natural numbers, not physical addresses.
#[total]
fn partition(base: u32, header: u32, body: u32, tail: u32, capacity: u32) -> (u32, u32, u32)
    requires { base + header + body + tail < capacity + 1 }
    ensures { result.0 ≡ base + header }
    ensures { result.1 ≡ base + header + body }
    ensures { result.2 ≡ base + header + body + tail }
    ensures { result.2 < capacity + 1 }
{
    let payload = base + header;
    let trailer = payload + body;
    let end = trailer + tail;
    (payload, trailer, end)
}

#[total]
fn advance_window(start: u32, remaining: u32, chunk: u32, capacity: u32) -> (u32, u32)
    requires { start + remaining < capacity + 1 }
    requires { chunk < remaining + 1 }
    ensures { result ≡ (start + chunk, remaining - chunk) }
    ensures { result.0 + result.1 ≡ start + remaining }
{
    (start + chunk, remaining - chunk)
}

#[total]
fn drain_two(start: u32, remaining: u32, a: u32, b: u32, capacity: u32) -> (u32, u32)
    requires { start + remaining < capacity + 1 }
    requires { a + b < remaining + 1 }
    ensures { result ≡ (start + a + b, remaining - (a + b)) }
    ensures { result.0 + result.1 ≡ start + remaining }
{
    let (next, left) = advance_window(start, remaining, a, capacity);
    advance_window(next, left, b, capacity)
}

#[total]
fn main() -> u8 {
    if partition(0, 32, 64, 4, 100).0 == 32
        && partition(0, 32, 64, 4, 100).1 == 96
        && partition(0, 32, 64, 4, 100).2 == 100
        && partition(4294967294, 1, 0, 0, 4294967295).2 == 4294967295
        && drain_two(10, 20, 4, 16, 30).0 == 30
        && drain_two(10, 20, 4, 16, 30).1 == 0
        && drain_two(4294967294, 1, 0, 1, 4294967295).0 == 4294967295
        && drain_two(0, 0, 0, 0, 0).1 == 0
    { 0 } else { 1 }
}
```
