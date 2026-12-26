# 136. MSI & MSI-X — 메시지 기반 PCIe 인터럽트

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

MSI(Message Signaled Interrupt)는 PCI 장치가 규정된 message address와 data를 사용해 interrupt 요청을 전달하는 방식이다. MSI-X는 table 및 vector 관리 등의 기능을 확장하며 실제 vector 할당과 routing은 OS·platform에 따른다.

## 2. 내부 구조와 동작

```text
Device event → Programmed MSI address/data write → Root/interrupt translation → CPU vector → Driver handler
```

- legacy INTx와 MSI/MSI-X의 전달 방식과 sharing 특성이 다르다. MSI-X table/PBA와 per-vector masking 등 지원 기능을 이해한다.
- Linux는 pci_alloc_irq_vectors 등으로 vector를 할당하고 driver가 handler를 등록하도록 지원한다. 요청한 vector 수가 반드시 모두 제공되는 것은 아니다.
- device interrupt cause/status, vector mapping, CPU affinity 및 handler acknowledgment를 구분한다. DMA visibility와 ordering의 적용 범위는 PCIe/OS 규칙을 확인한다.

## 3. 세 가지 이해 사례

1. DMA completion queue별 vector를 사용하면 interrupt 분산에 유리할 수 있지만 queue/vector mapping을 정확히 설정해야 한다.
2. MSI message가 전달되어 handler가 호출됐어도 descriptor의 status 처리와 payload 검증이 잘못될 수 있다.
3. 특정 vector만 누락될 때 MSI-X mask, table index, event routing 및 OS vector allocation을 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

device cause, allocated vectors, MSI/MSI-X enable/mask, IRQ count/affinity, queue completion 및 driver log를 연결한다.

## 5. 면접에서 설명하기

**질문:** MSI-X는 무조건 MSI보다 빠른가?

**답:** 아니다. 더 유연한 vector 관리와 분산에 도움이 될 수 있으나 workload, handler 및 system 설정에 따라 성능이 달라진다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [13-pcie](13-pcie.md) · [76-arm-gic](76-arm-gic.md) · [98-irq-bottom-half](98-irq-bottom-half.md)

- <https://docs.kernel.org/PCI/msi-howto.html>
- <https://docs.kernel.org/PCI/pci.html>

[전체 개념 목차](README.md)
