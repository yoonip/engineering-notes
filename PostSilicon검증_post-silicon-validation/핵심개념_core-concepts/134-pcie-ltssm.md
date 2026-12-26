# 134. LTSSM — PCIe 링크 초기화와 상태 머신

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

LTSSM(Link Training and Status State Machine)은 PCIe physical/link training 및 관련 상태 전이를 제어하는 규격상 상태 머신이다. 초기 연결, 속도 변경, recovery 및 저전력 상태의 진입·이탈을 이해하는 데 핵심이다.

## 2. 내부 구조와 동작

```text
Detect → Polling → Configuration → L0 | Recovery / Disabled / low-power states (conditions vary)
```

- Detect에서 receiver 존재 확인, Polling에서 training sequence 교환, Configuration에서 lane/link 구성 등이 이루어질 수 있다. 실제 substate와 전이 조건은 세대별 규격을 따른다.
- L0는 정상 전송 상태이지만 payload integrity, software enumeration 및 모든 동작 마진을 보장하지 않는다.
- Recovery는 재훈련, 속도 변경 또는 오류 복구와 관련될 수 있다. 특정 state에 반복적으로 머무는 현상은 원인 추론의 단서이지 원인 자체는 아니다.

## 3. 세 가지 이해 사례

1. x2로 기대한 link가 x1로 협상되면 lane별 receiver detect, training 및 physical channel 상태를 비교한다.
2. Gen1에서는 link가 정상인데 Gen2 이상에서 반복 recovery가 생기면 speed-dependent margin, refclock 및 configuration 차이를 검토한다.
3. reset 후 Detect에서 멈추면 power/refclock/PERST 상태와 endpoint 준비 조건을 먼저 구분한다.

## 4. 실무에서 보는 증거와 오류 판단

LTSSM state/substate history, negotiated speed/width, reset, clock, lane status, error count 및 training retry를 연계한다.

## 5. 면접에서 설명하기

**질문:** L0 상태면 PCIe validation이 완료된 것인가?

**답:** 아니다. link operational 조건이며 configuration, protocol traffic, DMA, IRQ 및 margin 검증은 별개다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [16-serdes](16-serdes.md) · [138-pcie-reset](138-pcie-reset.md) · [141-pcie-link-equalization](141-pcie-link-equalization.md)

- <https://pcisig.com/specifications>
- <https://pcisig.com/faq>

[전체 개념 목차](README.md)
