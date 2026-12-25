# 07. Devicetree — 장치 트리와 DTB

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

동적 탐색만으로 알 수 없는 하드웨어 구성과 자원·연결 관계를 트리 형태로 표현하는 데이터 구조다. DTS는 사람이 읽는 소스 표현, DTB는 전달되는 바이너리 표현이다. 드라이버 구현 자체는 아니다.

## 2. 구조와 흐름

```text
DTS + includes → DT compiler → DTB → Firmware/kernel parse → Device/driver match
```

- compatible은 장치의 호환 식별자다. reg는 부모 버스의 #address-cells/#size-cells에 따라 주소와 크기를 나타낸다. ranges는 주소 변환을 설명할 수 있다.
- interrupts와 interrupt-parent는 interrupt controller binding을 따른다. clocks/resets, phandle, dma-ranges 등도 해당 binding의 규칙을 지켜야 한다.
- status, reserved-memory, chosen/bootargs 등은 시스템 동작에 영향을 준다. binding schema 검증은 잘못된 속성을 찾지만 실제 전기 연결·타이밍 정확성까지 보증하지 않는다.

## 3. 이해를 돕는 사례

1. reg의 두 셀을 주소·크기로 가정했는데 부모가 주소 두 셀을 요구한다면 전체 해석이 어긋난다.
2. compatible 문자열이 driver match table과 일치하지 않으면 장치 노드가 있어도 의도한 probe가 호출되지 않을 수 있다.
3. 같은 SoC라도 보드마다 clock source나 IRQ 배선이 달라 DTB를 그대로 재사용하면 문제가 발생할 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- DTS/DTB 버전, binding, 실제 SoC map, bootloader가 전달한 최종 FDT를 대조한다.
- 모든 장치가 DT를 사용하는 것은 아니다. ACPI와 PCI 동적 열거 등도 존재한다.

## 5. 스스로 설명하기

**질문:** Device Tree를 변경하면 드라이버 코드가 자동 생성되는가?

**답:** 아니다. 하드웨어 기술 데이터를 제공하며 이미 구현된 드라이버가 그 정보를 해석한다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [06-linux-device-driver](06-linux-device-driver.md) · [04-register-mmio](04-register-mmio.md) · [11-interrupt](11-interrupt.md)

- [Devicetree Specification](https://devicetree-specification.readthedocs.io/en/stable/)
- [Linux DT bindings](https://docs.kernel.org/devicetree/bindings/index.html)

[전체 개념 목차](README.md)
