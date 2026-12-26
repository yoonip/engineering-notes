# 117. LPDDR·HBM·DDR — 메모리 계열 비교

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DDR, LPDDR 및 HBM은 각각 다른 제품 목표와 interface를 갖는 DRAM 규격 계열이다. LPDDR은 저전력 모바일·임베디드 환경, HBM은 높은 대역폭의 집적 package 연결에 활용되는 경우가 많다. 실제 세대별 특성을 확인한다.

## 2. 내부 구조와 동작

```text
CPU/accelerator → Controller(s) → PHY/channel(s) → External DRAM or stacked HBM
```

- bandwidth는 channel별 data rate×payload width의 합으로 근사한다. DDR과 LPDDR의 bus width, channel 구성, command 및 power state는 세대별 차이가 있다.
- HBM은 stacked DRAM과 wide interface, package/interposer 등의 집적 방식으로 높은 aggregate bandwidth를 제공할 수 있다. stack/channel/pseudo-channel 및 ECC 지원은 구현에 따라 다르다.
- capacity, bandwidth, latency, power per bit, package/thermal 조건의 tradeoff를 함께 평가한다. 높은 대역폭이 모든 random access latency 개선을 뜻하지 않는다.

## 3. 세 가지 이해 사례

1. 가상의 256-bit aggregate bus가 4 Gbit/s per pin이라면 이론 대역폭은 128 GB/s다. protocol overhead와 실제 scheduling은 제외한다.
2. AI accelerator의 compute unit이 빨라도 HBM traffic이 포화되면 throughput이 memory-bound가 된다.
3. LPDDR의 low-power state 복귀 지연 때문에 idle 이후 첫 access의 latency가 달라질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

memory generation, channel width/count, data rate, capacity, ECC, power state, training 및 measured bandwidth의 단위를 비교한다.

## 5. 면접에서 설명하기

**질문:** HBM이 일반 DDR보다 모든 workload에서 빠른가?

**답:** 아니다. aggregate bandwidth의 장점과 단일 접근 latency, workload locality, controller 및 thermal 제약은 별개다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [18-power-thermal](18-power-thermal.md) · [58-gpu-npu](58-gpu-npu.md) · [194-roofline](194-roofline.md)

- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
