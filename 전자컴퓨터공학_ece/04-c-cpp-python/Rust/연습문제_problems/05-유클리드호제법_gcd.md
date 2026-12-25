# 유클리드 호제법

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

부호 없는 32비트 정수 a,b의 최대공약수입니다. 두 입력이 모두 0인 경우 이 연습에서는 0으로 정의합니다.

## 풀이와 문법

`while b != 0`에서 `(a,b) = (b,a % b)`로 나머지를 구합니다. b가 0일 때 루프가 끝나므로 0으로 나누지 않습니다.

## 정당성 및 비용

gcd(a,b)=gcd(b,a mod b)이며 b>0이면 나머지는 b보다 작습니다. 종료 시 a가 최대공약수입니다. 두 값이 양수일 때 O(log min(a,b))회 나머지 연산, 추가 공간 O(1)입니다.

## 예제와 검증

48,18 → 6; 0,0 → 0. 0..=80의 6,561쌍을 약수 역순 탐색과 대조합니다.

## English

Euclid's invariant preserves the gcd and the nonzero second operand strictly decreases.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
