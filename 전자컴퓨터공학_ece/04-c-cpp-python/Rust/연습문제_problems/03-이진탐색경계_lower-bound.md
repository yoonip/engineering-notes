# 이진 탐색으로 첫 번째 경계 찾기

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

오름차순 정렬된 i32 배열에서 target 이상인 첫 원소의 인덱스를 반환합니다. 없으면 배열 길이를 반환합니다.

## 풀이와 문법

`let (mut lo, mut hi)`는 반열린 탐색 구간을 초기화합니다. `lo + (hi-lo)/2`는 합의 오버플로를 피합니다. `values[mid] < target`이면 `lo = mid+1`, 아니면 `hi = mid`로 범위를 줄입니다.

## 정당성 및 비용

lo보다 작은 모든 위치의 값은 target 미만이며 hi 이상 위치는 target 이상이라는 불변식이 유지됩니다. 매번 구간이 감소하여 lo==hi에서 정답입니다. 시간 O(log n), 추가 공간 O(1)입니다. 입력이 정렬되지 않으면 계약 밖입니다.

## 예제와 검증

[1,3,3,7], target=3 → 1. 1,024개 마스크에서 만든 정렬 배열 × 10개 target = 10,240건을 선형 탐색과 비교합니다. 극단 정수도 검사합니다.

## English

Maintain a half-open search range and compare against a linear reference. Sorted input is a precondition.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
