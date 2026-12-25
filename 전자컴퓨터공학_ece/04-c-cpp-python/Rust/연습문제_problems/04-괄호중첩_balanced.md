# 스택으로 괄호 중첩 검사

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

문자열이 (), [], {} 세 괄호의 올바른 중첩으로 이루어졌는지 판별합니다. 다른 문자는 거절하며 빈 문자열은 허용합니다.

## 풀이와 문법

`Vec::new()`로 스택을 만들고 `bytes()`로 ASCII 괄호를 읽습니다. `match`의 여는 괄호 분기는 필요한 닫는 괄호를 push합니다. 닫는 괄호는 `pop()`의 `Option`과 비교합니다.

## 정당성 및 비용

스택은 아직 닫히지 않은 괄호가 기대하는 닫는 기호를 역순으로 보관합니다. 잘못된 닫힘 즉시 거절, 끝에는 비어야 합니다. 시간 O(n), 최악 추가 공간 O(n)입니다.

## 예제와 검증

([{}]) → true; ([)] → false; a → false. 정상/실패 예제 10건을 검사합니다.

## English

Push expected closing symbols. A mismatch, underflow, non-bracket byte or remaining stack rejects the input.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
