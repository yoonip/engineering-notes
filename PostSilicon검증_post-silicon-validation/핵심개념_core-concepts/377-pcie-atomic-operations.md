# 377. PCIe AtomicOps — FetchAdd·Swap·CAS의 지원 경계

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe Atomic Operations는 지원되는 requester, routing path 및 completer에서 특정 memory location의 atomic read-modify-write를 수행하는 transaction 계열이다. 일반 Memory Read/Write와 다르며 CPU의 모든 atomic instruction이 PCIe AtomicOp로 변환되는 것은 아니다.

## 2. 내부 구조와 동작

```text
AtomicOp request → Route with required capability → Target atomic operation → Completion with result
```

- FetchAdd, Swap, Compare-and-Swap 등의 지원 operation 및 operand width는 적용 PCIe specification과 capability에 따른다.
- requester enable, intermediate routing support, completer support 및 alignment 등이 충족되어야 한다. endpoint 하나의 capability만으로 전체 path 사용 가능성을 확정하지 않는다.
- atomicity와 memory ordering, device coherence 및 error/completion semantics를 구분한다. atomic transaction 하나로 전체 shared data structure의 동시성 요구가 자동 충족되는 것은 아니다.

## 3. 세 가지 이해 사례

1. 가상의 counter에서 fetch-and-add는 이전 값과 새로운 값의 관계를 하나의 atomic operation으로 표현한다.
2. CAS의 비교 실패는 정의된 operation 결과일 수 있으며 반드시 link error는 아니다.
3. unsupported path에서 request가 거부되면 capability discovery와 error reporting을 먼저 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

operation/width, requester and target capabilities, path routing, address/alignment, completion status/result, concurrent access 및 ordering contract를 비교한다.

## 5. 면접에서 설명하기

**질문:** PCIe AtomicOp가 있으면 device 간 모든 lock이 불필요한가?

**답:** 아니다. atomicity의 범위와 전체 알고리즘의 synchronization 및 lifecycle 요구가 별도로 존재한다.

## 6. 관련 개념과 참고 자료

[85-atomics-exclusive](85-atomics-exclusive.md) · [196-sriov](196-sriov.md) · [249-pcie-capabilities](249-pcie-capabilities.md) · [347-axi-exclusive-atomic](347-axi-exclusive-atomic.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/PCI/pci.html>

[전체 개념 목차](README.md)
