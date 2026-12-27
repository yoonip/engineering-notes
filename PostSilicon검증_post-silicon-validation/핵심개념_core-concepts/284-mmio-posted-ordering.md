# 284. MMIO Ordering — relaxed accessor·posted write·readback

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

MMIO 접근의 정확한 순서는 compiler, CPU memory type, interconnect 및 device protocol의 계약을 모두 만족해야 한다. Linux I/O accessor와 CPU/device barrier는 서로 다른 ordering 및 completion 의미를 가진다.

## 2. 내부 구조와 동작

```text
Software MMIO write → CPU/device ordering → Bus posted write/target → Optional safe readback → Observe effect
```

- readl/writel과 relaxed variant의 ordering 보장은 architecture와 Linux API 계약에 따른다. relaxed 접근을 사용할 때 필요한 추가 ordering이 무엇인지 검토한다.
- PCIe 등의 posted write는 requester가 write를 발행한 시점과 target에서 effect가 발생한 시점이 다를 수 있다. 지원되는 safe register readback 등의 방법은 device/OS 문서에 따른다.
- dma_wmb 같은 DMA ordering primitive는 shared DMA memory의 publication에 관련되며 MMIO posted-write flush 또는 cache maintenance 전체를 대체하지 않는다.

## 3. 세 가지 이해 사례

1. descriptor를 채운 뒤 doorbell을 쓰기 전에 descriptor visibility와 MMIO 접근 순서를 만족해야 한다.
2. interrupt mask register에 write한 직후 hardware event가 발생한다면 mask side effect가 언제 적용되는지 device 계약을 확인한다.
3. read-to-clear register를 단순 flush/readback 용도로 사용하면 원래 관측할 interrupt 상태를 지울 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

accessor type, memory mapping attribute, posted/non-posted transaction, DMA barrier, safe readback rule, device status 및 actual effect ordering을 확인한다.

## 5. 면접에서 설명하기

**질문:** DMB 하나만 추가하면 posted write의 장치 side effect 완료가 항상 보장되는가?

**답:** 아니다. CPU ordering과 interconnect/device completion의 의미가 다르므로 해당 protocol과 API 계약을 확인해야 한다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [12-memory-ordering](12-memory-ordering.md) · [133-pcie-completions](133-pcie-completions.md) · [207-volatile-atomic-barrier](207-volatile-atomic-barrier.md)

- <https://docs.kernel.org/driver-api/device-io.html>
- <https://docs.kernel.org/core-api/wrappers/memory-barriers.html>

[전체 개념 목차](README.md)
