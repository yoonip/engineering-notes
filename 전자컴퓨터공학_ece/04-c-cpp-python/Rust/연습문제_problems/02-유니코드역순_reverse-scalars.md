# 유니코드 문자열의 역순

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

입력: 유효한 UTF-8 문자열 `&str`. 유니코드 스칼라 값의 순서를 뒤집습니다. 사용자 인식 문자(grapheme cluster)를 뒤집는 문제와는 다릅니다.

## 풀이와 문법

`chars()`는 UTF-8 바이트가 아닌 유니코드 스칼라 값의 반복자입니다. `rev()`는 순서를 뒤집고 `collect()`는 반환 타입 `String`으로 모읍니다.

## 정당성 및 비용

각 스칼라 값이 한 번씩 역순으로 방문됩니다. 문자열의 바이트 수 n에 대해 시간 O(n), 출력 공간 O(n)입니다. 결합 문자는 그대로 분리될 수 있습니다.

## 예제와 검증

A한🙂 → 🙂한A; 빈 문자열 → 빈 문자열. `unicode_examples`에서는 결합 악센트도 확인합니다.

## English

Reverse Unicode scalar values, not UTF-8 bytes or grapheme clusters.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
