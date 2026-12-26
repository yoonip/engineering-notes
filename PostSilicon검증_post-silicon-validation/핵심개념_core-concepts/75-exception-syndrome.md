# 75. Exception & Fault Syndrome — 예외·fault 원인 레지스터

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

예외는 CPU의 일반 제어 흐름을 변경해 정의된 handler로 이동시키는 사건이다. synchronous exception, interrupt 및 architecture별 fault class를 구분하고 저장된 syndrome과 주소 정보로 원인을 분석한다.

## 2. 내부 구조와 동작

```text
Faulting instruction/event → Exception entry → Vector → Saved PC/status + syndrome → Handler
```

- AArch64에서는 ESR_ELx가 exception class 등 syndrome 정보를, FAR_ELx가 해당 예외에서 유효할 때 fault address를, ELR_ELx가 복귀 주소 정보를 제공한다.
- M-profile의 configurable fault와 HardFault는 CFSR/HFSR, MMFAR/BFAR 등 구현·유효성 조건에 따라 분석한다. A-profile register를 그대로 사용하지 않는다.
- precise/imprecise error, synchronous/asynchronous abort 및 exception nesting에 따라 fault를 일으킨 요청과 보고된 PC가 달라질 수 있다.

## 3. 세 가지 이해 사례

1. 가상 메모리 접근이 permission fault를 내면 translation 자체가 없다는 가설과 access permission 위반 가설을 구분한다.
2. NULL pointer로 인한 exception과 MMIO bus timeout에 의한 external abort는 같은 crash 화면이라도 원인 계층이 다르다.
3. handler에서 다시 fault가 발생하면 최초 fault 정보를 덮어쓸 수 있으므로 earliest snapshot이 중요하다.

## 4. 실무에서 보는 증거와 오류 판단

예외 class, access direction, address valid bit, PC·instruction, privilege, page table/MPU 및 device status를 연결한다.

## 5. 면접에서 설명하기

**질문:** FAR에 나온 주소가 항상 실패한 실제 물리 주소인가?

**답:** 아니다. architecture와 예외 유형에 따라 유효성·주소 종류가 다르며 보통 관련 virtual address 정보일 수 있다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [09-mmu-iommu](09-mmu-iommu.md) · [43-debug-jtag](43-debug-jtag.md) · [11-interrupt](11-interrupt.md)

- <https://developer.arm.com/documentation>
- <https://arm-software.github.io/CMSIS_6/latest/Core/index.html>

[전체 개념 목차](README.md)
