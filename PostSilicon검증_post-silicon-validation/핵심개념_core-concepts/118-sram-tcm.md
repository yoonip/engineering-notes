# 118. SRAM·TCM·Scratchpad — 가까운 메모리

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SRAM은 refresh 없이 유지되는 정적 memory cell을 사용하는 휘발성 메모리이며 cache, embedded SRAM, scratchpad 등에 쓰인다. TCM은 지원 CPU에서 core와 가까운 예측 가능한 access path를 제공하는 memory 영역이다.

## 2. 내부 구조와 동작

```text
CPU/core ↔ TCM / local SRAM | Cache ↔ fabric ↔ external DRAM
```

- cache는 hardware가 line mapping과 replacement를 관리하는 경우가 일반적이고 scratchpad/TCM은 software가 명시적으로 데이터·코드를 배치할 수 있다. 지원 기능은 core마다 다르다.
- TCM의 latency와 access arbitration, ECC/parity, instruction/data 구분 및 다른 bus master 접근 가능 여부를 TRM에서 확인한다.
- linker script와 startup 초기화는 SRAM/TCM placement를 실제 address map과 맞춰야 한다. memory domain의 retention 및 reset 동작도 중요하다.

## 3. 세 가지 이해 사례

1. 시간 제약이 있는 ISR을 TCM에 배치하면 external memory miss의 영향을 줄일 수 있지만 stack과 data 위치도 영향을 준다.
2. DMA controller가 CPU-local TCM 영역에 접근할 수 없는 시스템에서는 해당 주소의 DMA transfer가 실패할 수 있다.
3. warm reset 후 SRAM 값이 유지된다고 가정하면 startup이 일부 영역을 초기화하는 정책과 충돌할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

memory region, latency/access path, linker placement, cacheability, DMA accessibility, ECC 및 reset retention을 비교한다.

## 5. 면접에서 설명하기

**질문:** TCM은 CPU cache의 다른 이름인가?

**답:** 아니다. TCM은 명시적 address 영역으로 접근하는 local memory 구조이고 cache는 일반적으로 다른 메모리의 copy를 hardware가 관리한다.

## 6. 관련 개념과 참고 자료

[03-bare-metal](03-bare-metal.md) · [08-cache-coherency](08-cache-coherency.md) · [15-ddr](15-ddr.md) · [21-elf-linker](21-elf-linker.md)

- <https://developer.arm.com/documentation>
- <https://arm-software.github.io/CMSIS_6/latest/Core/index.html>

[전체 개념 목차](README.md)
