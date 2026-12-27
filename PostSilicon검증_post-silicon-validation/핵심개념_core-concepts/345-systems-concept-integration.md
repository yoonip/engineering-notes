# 345. Cross-Layer Diagnosis — Boot·MMIO·DMA·PCIe를 연결하는 사고

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

복합 SoC failure는 하나의 error code로 설명되지 않을 수 있다. CPU/firmware, OS/driver, interconnect, memory, physical link 및 test oracle의 계층을 연결해 최초로 요구 계약이 깨지는 위치를 찾아야 한다.

## 2. 내부 구조와 동작

```text
Specification → Boot/clock/reset → OS enumeration/probe → MMIO → Descriptor/mapping → Bus/link transfer → Completion → Payload oracle
```

- 각 계층의 checkpoint를 별도로 정의한다. link up, driver bind, MMIO response, DMA completion, expected data 및 recovery는 서로 다른 증거다.
- 주소, transaction identity, direction, length, memory attribute, ownership 및 timing 기준을 인접 계층 사이에서 추적한다. 원인 가설마다 관측을 비교한다.
- functional PASS와 performance/margin/reliability PASS를 구분한다. actual hardware evidence 없이 model/analysis의 결과를 physical measurement로 확장하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 endpoint가 열거되고 BAR read도 PASS지만 DMA payload가 틀리면 descriptor, DMA address, cache/ordering, AXI data path 및 oracle을 조사한다.
2. 동일 transfer가 cold boot에서는 정상이고 warm reset에서만 실패하면 retained state와 reset scope, old transaction을 비교한다.
3. 높은 throughput과 동시에 BER correction/replay 증가가 관측된다면 현재 기능 성공과 physical margin 위험을 별도 평가한다.

## 4. 실무에서 보는 증거와 오류 판단

checkpoint matrix, source/target identities, address/length/ID, first divergence, environment, competing hypotheses 및 accepted evidence level을 한 흐름으로 연결한다.

## 5. 면접에서 설명하기

**질문:** 복잡한 문제의 첫 분석은 어떤 register를 무작정 읽는 것인가?

**답:** 아니다. 요구사항과 정상/실패 checkpoint를 먼저 정의하고 가장 좁은 계층부터 근거를 수집한다.

## 6. 관련 개념과 참고 자료

[160-first-silicon-bringup](160-first-silicon-bringup.md) · [173-root-cause-analysis](173-root-cause-analysis.md) · [174-first-failure](174-first-failure.md) · [289-bandwidth-bottleneck-model](289-bandwidth-bottleneck-model.md)

- <https://docs.kernel.org/admin-guide/reporting-issues.html>
- <https://docs.kernel.org/core-api/dma-api-howto.html>

[전체 개념 목차](README.md)
