# 11. Interrupt — 인터럽트와 예외 처리

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

CPU가 계속 상태를 확인하지 않고 장치·타이머 등의 사건에 대응하도록 제어 흐름을 바꾸는 메커니즘이다. 예외는 동기적 오류와 비동기 인터럽트를 포함할 수 있다. 컨트롤러가 요청의 mask, priority, routing 및 pending/active 상태를 관리한다.

## 2. 구조와 흐름

```text
Device event → IRQ controller → CPU vector → ISR → Device acknowledge / controller completion → Resume
```

- Polling은 CPU가 상태를 반복 확인하는 방식이고 interrupt는 사건이 CPU에 전달되는 방식이다. 고빈도 사건에서는 interrupt coalescing이나 polling과의 혼합이 효율적일 수 있다.
- level-triggered는 원인 신호가 유지되는 동안 요청이 남을 수 있고 edge-triggered는 전이 사건을 포착한다. GIC의 EOI/deactivate와 장치 원인 clear는 별개다. 순서는 해당 장치·컨트롤러 계약에 따른다.
- MSI/MSI-X는 PCIe 장치가 메시지 쓰기를 발생시키는 인터럽트 전달 방식이다. Linux IRQ 번호와 하드웨어 interrupt ID, MSI vector의 숫자가 같은 것은 아니다.

## 3. 이해를 돕는 사례

1. DMA가 완료됐는데 interrupt count가 늘지 않는다면 장치 status, enable/mask, controller pending, CPU routing 순으로 단계를 나눈다.
2. ISR을 빠져나오자마자 재진입한다면 level interrupt 원인이 아직 clear되지 않았을 가능성을 검토한다.
3. interrupt가 도착하기 전에 wait 상태를 설정하지 않아 wakeup을 잃는 경우는 하드웨어 결함이 아닌 소프트웨어 동기화 오류일 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- IRQ 원인·mask·pending·active 상태와 CPU exception 정보를 구분한다. 이벤트 발생 횟수와 ISR 호출 횟수가 반드시 1:1인 것은 아니다.
- ISR 안에서 가능한 API와 sleeping 제약을 확인한다. completion과 데이터 visibility도 별개의 조건이다.

## 5. 스스로 설명하기

**질문:** MSI가 정상 발생하면 DMA 데이터도 정확한가?

**답:** 아니다. MSI 전달과 실제 데이터의 길이·값·순서 정확성은 각각 검증해야 한다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [04-register-mmio](04-register-mmio.md) · [10-dma](10-dma.md) · [13-pcie](13-pcie.md)

- [Linux generic IRQ](https://docs.kernel.org/core-api/genericirq.html)
- [Linux MSI HOWTO](https://docs.kernel.org/PCI/msi-howto.html)

[전체 개념 목차](README.md)
