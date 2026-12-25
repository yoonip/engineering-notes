# 04. Register & MMIO — 레지스터와 메모리 매핑 I/O

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

CPU가 특별한 주소를 읽고 쓰면 일반 RAM이 아니라 주변 장치의 제어·상태 회로와 통신할 수 있다. MMIO 주소는 SoC의 memory map에 정의된다. register의 비트 의미, 접근 폭, side effect가 계약이다.

## 2. 구조와 흐름

```text
CPU load/store → Address decoder/interconnect → Device register → Control/status
```

- 주소 = 장치 base + register offset이다. 가령 가상의 base 0x40000000, offset 0x10은 0x40000010이다. 실제 주소는 TRM과 매핑 정책을 따른다.
- RO/RW/WO, W1C(write-one-to-clear), W1S, read-to-clear 및 reserved bit는 각각 다르게 처리한다. W1C에 일반 read-modify-write를 쓰면 의도치 않은 다른 상태 비트까지 clear할 수 있다.
- C의 volatile은 특정 컴파일러 최적화 제한에 필요할 수 있지만 하드웨어 ordering, atomicity, cache maintenance를 보장하지 않는다. Linux에서는 ioremap 및 readl/writel 등 적절한 I/O API를 사용한다.

## 3. 이해를 돕는 사례

1. CTRL의 bit 3만 일반 RW로 set하려면 기존 값과 (1 << 3)을 OR하는 방식이 가능하지만, register의 읽기/쓰기 부작용이 없어야 한다.
2. W1C status=0b1011에서 bit 1만 지우는 쓰기 값은 0b0010이다. 다른 비트에는 0을 쓴다.
3. 읽을 때마다 interrupt status가 clear되는 register라면 디버거의 추가 read도 관측 대상 상태를 바꿀 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- reset value, access width/alignment, endian, clock/reset, privilege, memory type을 별도로 체크한다.
- DMA 주소·물리 주소·CPU 가상 주소는 숫자가 같다고 보장되지 않는다.

## 5. 스스로 설명하기

**질문:** volatile 포인터만 사용하면 안전한 MMIO인가?

**답:** 아니다. 장치별 접근 규칙, 주소 매핑, 순서 보장, bus 및 OS API를 함께 지켜야 한다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [12-memory-ordering](12-memory-ordering.md) · [14-axi-amba](14-axi-amba.md) · [11-interrupt](11-interrupt.md)

- [Linux device I/O](https://docs.kernel.org/driver-api/device-io.html)
- [AMD Zynq-7000 TRM](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM)

[전체 개념 목차](README.md)
