# 배열에서 값의 개수

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

입력: i32 슬라이스와 찾을 값. 같은 값을 가진 원소의 수를 반환합니다. 빈 배열의 결과는 0입니다.

## 풀이와 문법

`values: &[i32]`는 원소를 소유하지 않는 읽기 전용 슬라이스입니다. `iter()`로 각 `&i32`를 방문하고, `filter`의 인자는 그 참조를 다시 빌리므로 `|&&value|` 패턴으로 `i32` 값을 꺼냅니다. 조건이 참인 원소를 `count()`로 셉니다.

## 정당성 및 비용

순회한 접두 구간에서 일치한 수만 누적되므로 마지막에는 전체 일치 개수가 됩니다. 시간 O(n), 추가 공간 O(1)입니다.

## 예제와 검증

[1, 2, 1, -1], target=1 → 2; [], target=1 → 0. `count_examples` 검사.

## English

Count equal elements by borrowing a slice and filtering its iterator. An empty slice yields zero.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
