# 소유권을 유지하는 고정 용량 FIFO

[목록](../README.md) · [실행 가능한 전체 소스](../src/lib.rs) · [검증 기록](../VALIDATION.md)

## 문제와 입력 조건

용량 N인 제네릭 큐입니다. push는 가득 찼을 때 입력값을 Err로 돌려주며 기존 데이터를 덮어쓰지 않습니다. pop은 비었을 때 None입니다. N=0도 허용합니다.

## 풀이와 문법

`[Option<T>; N]`은 슬롯의 유효성을 나타냅니다. `head`는 첫 원소, `len`은 저장 개수입니다. `push(&mut self, value: T)`는 값을 이동시키고, 꼬리 인덱스는 wrap 위치를 나누어 계산합니다. `take()`는 슬롯의 소유권을 반환하고 슬롯을 None으로 바꿉니다.

## 정당성 및 비용

0≤len≤N이며 논리 순서의 연속 len개 슬롯이 Some이라는 불변식을 유지합니다. push/pop은 O(1), 초기화 O(N), 저장 공간 O(N)입니다. 단일 소유자의 순차 모델이며 lock-free·ISR·DMA 동기화는 보장하지 않습니다.

## 예제와 검증

N=0,1,3,8에서 각각 1,024가지 10회 push/pop 조합을 VecDeque 기준 모델과 비교합니다. String을 이동하는 비 Copy 테스트도 포함합니다.

## English

A const-generic bounded FIFO returns rejected values to their owner. Sequential behavior is compared with VecDeque.

The shared crate contains the tested implementation and unit tests. Run `cargo test --offline` from its directory. The documented PASS refers to local compiler/CI checks, not a website judge score.
