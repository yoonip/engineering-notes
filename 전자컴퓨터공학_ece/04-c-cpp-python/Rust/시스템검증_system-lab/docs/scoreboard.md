# 레지스터 Scoreboard: WSTRB와 데이터 정확성

[실행 코드](../src/scoreboard.rs) · [검사 코드](../tests/scoreboard.rs) · [레지스터 맵](../fixtures/register_map.csv) · [데이터 오류 fixture](../fixtures/axi_data_bad.csv)

## 1. 설계

프로토콜 monitor가 받아들인 transaction event를 독립 참조 모델에 전달합니다. 레지스터마다 address, reset, writable_mask를 정의합니다. 이 모형은 정상 B 응답이 받아들여질 때 쓰기를 반영하며 R 응답이 받아들여질 때 현재 값을 비교합니다. 같은 사이클에 동일 주소의 쓰기/읽기 응답이 있으면 실제 순서가 모호하다고 판단하여 Ambiguous를 반환합니다. 실제 장치가 언제 값을 반영하는지는 장치 계약에 따라 다를 수 있습니다.

```text
byte_enable_mask = expand(WSTRB)
effective_mask = byte_enable_mask & writable_mask
next = (old & !effective_mask) | (write_data & effective_mask)
```

예를 들어 old=0xa5a55a5a, write_data=0x11223344, WSTRB=0101, writable_mask=0x00ffffff이면 byte lane 0과 2만 변경되며 결과는 0xa5225a44입니다. 예약된 상위 바이트는 그대로입니다.

## 2. 참조 모델의 오류 정책

| 대상 | 모델의 정책 |
|---|---|
| 등록된 주소 | OKAY 응답 |
| 등록되지 않은 주소 | DECERR 응답, read value는 비교하지 않음 |
| writable_mask=0 | 이 예제에서는 OKAY와 불변 데이터 |
| WSTRB 범위 초과 | 거절 |
| 동일 주소 동시 read/write response | Ambiguous |
| 한 사이클 내 다른 event의 값 오류 | 전체 Scoreboard 상태 rollback |

W1C, read-to-clear, self-clearing bit, 비동기 하드웨어 갱신을 일반 RW mask와 같다고 가정하지 않습니다. 새로운 장치에는 각 레지스터의 동작을 정의한 모델이 필요합니다.

## 3. 결정적인 반례

```bash
cargo run --offline --quiet -- axi-check fixtures/axi_data_bad.csv 2
# PASS AXI cycles=2 responses=1

cargo run --offline --quiet -- axi-score fixtures/axi_data_bad.csv 2 fixtures/register_map.csv
# FAIL line 3: ReadValue { address: 8, expected: 42, observed: 43 }
```

두 번째 명령은 종료 코드 1을 반환합니다. 이 결과가 의미하는 것은 정상적인 VALID/READY 순서만으로 read data의 정확성을 보장할 수 없다는 것입니다. 실제 검증에서는 동일 캡처에 Protocol Assertion과 Reference Model/Scoreboard 검사를 분리하여 적용할 수 있습니다.

정상 trace에는 PASS AXI_SCORE cycles=4 responses=2가 관측됐습니다. 테스트에서는 16개 모든 WSTRB 값의 마스크를 독립 비트 모델과 비교하고, 주소 해석 오류와 기대 응답, 데이터 오류, 원자적 rollback 및 중복/잘못된 주소 설정을 확인했습니다.
