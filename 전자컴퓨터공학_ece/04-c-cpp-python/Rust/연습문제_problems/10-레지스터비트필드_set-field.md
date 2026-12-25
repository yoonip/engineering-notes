# 레지스터 비트 필드 수정 모델

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

u32 word에서 shift 위치부터 width개 비트를 value로 교체합니다. 폭, 시프트 또는 값이 필드 범위를 벗어나면 None입니다.

## 풀이와 문법

`width == 0 || shift >= 32 || width > 32-shift` 검사로 안전한 시프트 범위를 확보합니다. `u32::MAX >> (32-width)`는 낮은 width비트 마스크를 만듭니다. `(word & !mask) | (value << shift)`는 원래 필드만 지우고 새 값을 합칩니다.

## 정당성 및 비용

필드 외부 비트는 mask가 0이므로 유지됩니다. 필드 내부는 원래 값이 제거된 뒤 value가 기록됩니다. 시간/공간 O(1)입니다. 실제 MMIO의 W1C, 읽기 부작용, 예약 비트, 메모리 배리어는 별도의 장치 계약이 필요합니다.

## 예제와 검증

0xA5, shift=4,width=4,value=3 → 0x35. 4개 word×33개 shift×34개 width×6개 value=26,928건을 비트별 기준 모델과 비교합니다.

## English

Validate the bit range before shifting and preserve every non-field bit. This is a register-value model, not a hardware write.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
