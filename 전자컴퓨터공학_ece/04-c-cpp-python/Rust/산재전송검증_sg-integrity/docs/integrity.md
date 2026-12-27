# 대용량 바이너리 비교 및 오류 위치 분석

[실행 코드](../src/compare.rs) · [테스트](../tests/compare.rs) · [Python 독립 생성기](../tools/fixtures.py)

## 1. 파일 전체를 메모리에 담지 않는 이유

실제 검증의 DMA 데이터는 수 MiB부터 훨씬 커질 수 있습니다. 비교기는 64 KiB 버퍼 두 개만 사용하고 mismatch 예제의 개수도 상한을 둡니다. 전체 파일을 Vec으로 로드하는 방식보다 메모리 사용이 입력 크기에 비례해 증가하지 않습니다.

Read::read가 요청한 길이를 항상 반환하는 것은 아닙니다. fill은 버퍼를 채우거나 EOF에 도달할 때까지 읽으며 Interrupted는 다시 시도하고 다른 오류는 전파합니다. 한쪽이 짧게 읽혔다는 이유만으로 논리적인 byte mismatch로 처리하지 않습니다. 이 구현은 일반 파일과 안정적으로 EOF를 나타내는 Read 입력을 전제로 합니다.

## 2. 오류 카운터의 정의

| 결과 필드 | 의미 |
|---|---|
| expected_bytes, actual_bytes | 각각 실제 읽은 전체 길이 |
| compared_bytes | 두 스트림에서 짝지어 비교한 바이트 |
| mismatched_bytes | XOR 결과가 0이 아닌 paired byte 개수 |
| differing_bits | 모든 paired XOR의 popcount 합계 |
| lane_bit_errors | byte 내 bit position 0~7의 차이 개수 |
| examples | 처음 발견한 일부 mismatch의 절대 offset과 값 |

```rust
let xor = a[i] ^ b[i];
if xor != 0 {
    r.differing_bits += u128::from(xor.count_ones());
}
```

XOR의 1은 서로 다른 비트입니다. byte mismatch가 3개라도 bit mismatch는 3개보다 많을 수 있습니다. lane_bit_errors의 lane은 byte 내 비트 위치이지 물리 SerDes lane 또는 DDR 데이터 핀의 정체성을 의미하지 않습니다. 그런 물리 관계를 분석하려면 실제 데이터 매핑 정보가 필요합니다.

## 3. 실제 독립 fixture 실행

Python은 bytes(range(256))*16384로 4 MiB의 데이터를 생성하고 세 위치를 각각 반전시킵니다.

| offset | 기대 | 관측 | XOR | 비트 오류 |
|---|---|---|---|---:|
| 0x0000ffff | 0xff | 0x7e | 0x81 | 2 |
| 0x00010000 | 0x00 | 0x04 | 0x04 | 1 |
| 0x003fffff | 0xff | 0x00 | 0xff | 8 |

두 위치는 비교 버퍼의 바로 앞뒤에 있어 경계에서 offset이 잘못 누적되는 문제를 확인합니다. 마지막 위치는 파일 마지막 바이트입니다. Python bit_count 기준과 Rust의 결과가 3바이트, 11비트로 일치했습니다.

파일을 한 바이트 잘라낸 별도 실험은 짝지어 비교한 모든 바이트가 같고 differing_bits=0이지만 실제 길이는 4,194,303이므로 FAIL입니다. 누락 데이터를 정상 데이터로 취급하지 않습니다.

## 4. 검증 범위

65,536개의 모든 u8 값 쌍을 비교하면 동일 쌍 256개를 제외한 65,280개가 다르며 총 262,144비트 차이가 발생합니다. 각 비트 위치의 불일치는 32,768개입니다. 독립 수학적 예상과 실제 프로그램 결과가 일치하는지 확인합니다.

추가 테스트는 강제 short read, EINTR, chunk 경계 및 read error를 검증합니다. 고정 패턴은 우발적인 데이터 손상 검사에 적합하지만 CRC 또는 암호 인증과는 별개입니다. 파일 비교의 bit mismatch 비율을 실제 SerDes BER로 해석하지 않습니다.
