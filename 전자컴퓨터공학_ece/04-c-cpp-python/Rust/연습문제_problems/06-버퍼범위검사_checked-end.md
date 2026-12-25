# 정수 오버플로 없는 버퍼 범위 검사

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

offset, size, capacity는 u32입니다. 수학적 합 offset+size가 capacity 이하인 경우 끝 위치 `Some(end)`, 그렇지 않으면 `None`을 반환합니다. 끝 위치는 포함되지 않는 경계입니다.

## 풀이와 문법

`checked_add`는 오버플로 시 `None`을 반환합니다. `?`는 None을 호출자에게 전달합니다. `(end <= capacity).then_some(end)`로 실제 용량을 검사합니다.

## 정당성 및 비용

수학적 합이 u32를 넘으면 capacity도 넘습니다. 표현 가능한 합만 검사하면 명세와 일치합니다. 32비트 wrapping 연산으로 합이 0이 되는 반례를 별도 확인합니다. 시간/공간 O(1)입니다.

## 예제와 검증

offset=u32::MAX, size=1, capacity=u32::MAX → None. 64³=262,144건과 7³=343건의 큰 값 경계를 u64 기준 모델과 대조합니다.

## English

Use checked addition before comparing the end offset with capacity. This is a pure arithmetic model, not actual DMA or MMIO.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
