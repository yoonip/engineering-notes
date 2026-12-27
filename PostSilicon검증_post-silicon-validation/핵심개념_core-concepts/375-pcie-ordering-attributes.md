# 375. PCIe Ordering Attributes — Relaxed Ordering·No Snoop

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe transaction은 request type과 traffic class, ID 및 attribute 등에 따른 ordering 규칙을 갖는다. Relaxed Ordering과 No Snoop 등은 특정 transaction의 처리 조건에 영향을 줄 수 있으며 software memory model과 구분해야 한다.

## 2. 내부 구조와 동작

```text
Requester publishes transaction → Ordering/attributes interpreted by fabric → Completer → Visible data or status
```

- Relaxed Ordering(RO)은 규격이 허용하는 범위에서 ordering 제약을 완화할 수 있다. 모든 transaction을 임의 순서로 처리해도 된다는 뜻은 아니다.
- No Snoop은 snoop/coherency 관련 attribute이며 모든 platform이 동일하게 처리하거나 자동으로 noncoherent memory를 만드는 것은 아니다. system capability와 policy를 확인한다.
- posted write, non-posted request 및 completion의 ordering은 transaction type, attributes 및 routing context에 의존한다. OS DMA API와 device-specific publication rules를 지켜야 한다.

## 3. 세 가지 이해 사례

1. descriptor data와 doorbell의 순서가 중요할 때 transaction attribute를 무시하면 completion 이전 data visibility 문제가 생길 수 있다.
2. RO를 사용한 workload에서 throughput이 개선되더라도 end-to-end order와 data integrity를 별도 검증한다.
3. No Snoop 관련 동작이 platform 설정에 따라 달라질 수 있어 동일 device의 다른 host 결과를 그대로 일반화하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

request/response type, requester identity, RO/NS attributes, traffic class, cache policy, ordering requirement 및 actual completion/data sequence를 기록한다.

## 5. 면접에서 설명하기

**질문:** Relaxed Ordering은 CPU의 memory_order_relaxed와 정확히 같은 기능인가?

**답:** 아니다. PCIe transaction ordering과 C/C++ 언어의 atomic ordering은 다른 계층의 계약이다.

## 6. 관련 개념과 참고 자료

[12-memory-ordering](12-memory-ordering.md) · [133-pcie-completions](133-pcie-completions.md) · [284-mmio-posted-ordering](284-mmio-posted-ordering.md) · [374-pcie-address-windows](374-pcie-address-windows.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/core-api/dma-api-howto.html>

[전체 개념 목차](README.md)
