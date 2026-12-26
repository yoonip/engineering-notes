# 78. MPU — Memory Protection Unit

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

MPU는 주소 영역별 접근 권한과 memory attribute를 적용해 잘못된 접근을 제한하는 장치다. 일반적인 MPU는 MMU와 달리 가상 주소를 다른 물리 주소로 mapping하는 기능을 제공하지 않는다.

## 2. 내부 구조와 동작

```text
CPU access → Region match / permissions / attributes → Allow or fault
```

- region base/limit 또는 size/alignment 방식은 architecture 버전에 따라 다르다. 겹치는 영역의 priority와 background/default map 규칙도 확인한다.
- privileged/unprivileged, read/write, execute-never 및 memory type 설정으로 code/data/peripheral 접근을 분리할 수 있다.
- RTOS에서 task별 MPU context를 적용하면 task isolation에 도움을 줄 수 있다. DMA master는 CPU MPU의 보호 범위에 자동으로 포함되지 않을 수 있다.

## 3. 세 가지 이해 사례

1. stack 영역의 접근을 넘어가도록 설정된 guard region이 있다면 overflow를 fault로 검출할 수 있다.
2. peripheral MMIO를 일반 cacheable RAM처럼 설정하면 의도하지 않은 접근 동작이 발생할 수 있다.
3. task A가 task B의 영역에 쓰기를 시도할 때 CPU MPU가 permission fault를 내도록 구성할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

region 설정, priority, current privilege, fault syndrome, access width와 CPU/DMA 보호 경계를 비교한다.

## 5. 면접에서 설명하기

**질문:** MPU를 설정하면 외부 DMA의 모든 잘못된 접근도 막는가?

**답:** 아니다. CPU 접근 보호와 device DMA isolation은 다른 문제이며 별도 bus firewall/IOMMU 등이 필요할 수 있다.

## 6. 관련 개념과 참고 자료

[03-bare-metal](03-bare-metal.md) · [09-mmu-iommu](09-mmu-iommu.md) · [79-memory-attributes](79-memory-attributes.md) · [75-exception-syndrome](75-exception-syndrome.md)

- <https://arm-software.github.io/CMSIS_6/latest/Core/index.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
