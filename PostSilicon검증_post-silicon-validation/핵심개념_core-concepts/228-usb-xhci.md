# 228. USB Host Controller & xHCI — 호스트의 전송 큐

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

xHCI는 지원되는 USB host controller의 software interface를 정의하며 command ring, transfer ring, event ring 및 doorbell 등의 구조를 사용한다. USB device protocol과 host controller programming model은 별개 계층이다.

## 2. 내부 구조와 동작

```text
USB driver/stack → xHCI command/transfer TRBs → Controller → USB endpoint → Event ring → Completion
```

- TRB(Transfer Request Block)는 ring에서 command, transfer 또는 event를 표현하는 자료구조다. type과 field는 xHCI 규격을 따른다.
- cycle bit, enqueue/dequeue pointer, ring segment 및 event completion code는 ownership과 wrap 처리를 관리한다. memory ordering, DMA mapping 및 interrupt 처리도 필요하다.
- device slot, endpoint context, address/configuration 및 transfer type은 연결·열거 이후의 자원 설정과 관련된다. reset/disconnect 시 pending transfer를 정리한다.

## 3. 세 가지 이해 사례

1. USB 장치 연결은 감지되지만 command completion이 오지 않는다면 port status, controller state, command ring 및 event ring을 구분한다.
2. ring wrap 뒤 특정 transfer만 사라지면 cycle-state 및 pointer update 규칙을 확인한다.
3. disconnect 뒤 old completion이 새 device instance와 혼동되지 않도록 lifecycle과 transaction identity를 고려한다.

## 4. 실무에서 보는 증거와 오류 판단

port status, slot/endpoint ID, TRB type/address, ring/cycle state, doorbell, event code, IRQ 및 reset sequence를 연결한다.

## 5. 면접에서 설명하기

**질문:** USB protocol analyzer가 xHCI 내부 ring 상태를 직접 보여주는가?

**답:** 아니다. 외부 bus transaction과 host controller 내부 descriptor/event 상태는 서로 다른 관측 계층이다.

## 6. 관련 개념과 참고 자료

[53-usb](53-usb.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md) · [11-interrupt](11-interrupt.md) · [48-error-recovery](48-error-recovery.md)

- <https://www.usb.org/documents>
- <https://docs.kernel.org/driver-api/usb/index.html>

[전체 개념 목차](README.md)
