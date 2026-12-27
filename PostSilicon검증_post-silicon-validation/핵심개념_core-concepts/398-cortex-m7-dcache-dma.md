# 398. Cortex-M7 Cache & DMA — cache line과 peripheral buffer

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Cortex-M7 기반 MCU에서 data cache가 활성화되면 CPU의 cached data와 외부 DMA master가 관측하는 memory가 일치하지 않을 수 있다. cache policy와 memory region, DMA 접근 가능 범위를 확인해야 한다.

## 2. 내부 구조와 동작

```text
CPU cache ↔ System SRAM/DRAM ↔ DMA/peripheral | Explicit ownership and cache synchronization
```

- 일반적으로 non-coherent DMA에서는 CPU write data의 visibility와 DMA write 이후 CPU stale cache를 적절한 cache maintenance 및 memory policy로 관리해야 한다.
- cache maintenance는 cache line granularity에 영향을 받는다. unrelated object와 line을 공유하면 invalidate/clean 과정에서 다른 data에 부작용이 생길 수 있어 alignment와 ownership이 중요하다.
- TCM, SRAM bank 및 bus matrix의 DMA 접근 가능 여부는 해당 MCU에 따라 달라진다. MPU로 noncacheable 영역을 구성하는 방법의 지원 여부도 확인한다.

## 3. 세 가지 이해 사례

1. CPU가 buffer에 쓰고 DMA가 이전 값을 읽는 경우 dirty cache line과 DMA 방향을 조사한다.
2. RX buffer를 포함하는 line에 다른 dirty 변수가 함께 있다면 무분별한 invalidate가 해당 변수의 변경을 잃게 할 수 있다.
3. D-cache를 비활성화하자 증상이 없어졌다는 관측은 coherency 가설을 강화하지만 근본 원인을 확정하지는 않는다.

## 4. 실무에서 보는 증거와 오류 판단

MCU memory/bus map, cache line geometry, buffer address/alignment, MPU attributes, DMA direction, ownership 및 synchronization method를 확인한다.

## 5. 면접에서 설명하기

**질문:** Cortex-M7은 MCU이므로 cache coherency 문제가 없는가?

**답:** 아니다. cache와 non-coherent DMA의 상호작용은 해당 system architecture에 따라 중요할 수 있다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [78-mpu](78-mpu.md) · [84-cache-maintenance](84-cache-maintenance.md) · [118-sram-tcm](118-sram-tcm.md)

- <https://arm-software.github.io/CMSIS_6/latest/Core/group__Dcache__functions__m7.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
