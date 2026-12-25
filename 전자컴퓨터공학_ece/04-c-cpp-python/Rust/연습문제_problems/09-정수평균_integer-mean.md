# 오버플로 없는 정수 평균

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

u64 배열의 평균을 정수 몫으로 반환하며 빈 배열은 None입니다. 소수 부분은 버립니다.

## 풀이와 문법

빈 배열을 먼저 검사합니다. `map(|&x| u128::from(x)).sum()`으로 u128 누산을 하고 길이로 나눕니다. `u64::try_from(...).ok()`는 좁히는 변환을 명시합니다.

## 정당성 및 비용

64비트 이하 usize 환경에서 길이는 최대 2^64-1이고 각 값도 최대 2^64-1이므로 합은 2^128 미만입니다. 평균은 u64 범위에 들어갑니다. 시간 O(n), 추가 공간 O(1)입니다.

## 예제와 검증

[2,3] → Some(2); [u64::MAX,u64::MAX] → Some(u64::MAX). 빈 입력과 극단값 4건 검사.

## English

Accumulate in u128 to prevent overflow for slices on supported hosts with usize of at most 64 bits.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
