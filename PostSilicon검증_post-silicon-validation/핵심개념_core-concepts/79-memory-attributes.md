# 79. Memory Attributes — Normal·Device·Cacheability·Shareability

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Arm의 memory attribute는 주소 영역을 어떤 규칙으로 접근하는지 정의한다. Normal memory와 Device memory, cacheability, shareability 및 access permission을 올바르게 설정해야 CPU·장치 상호작용이 맞는다.

## 2. 내부 구조와 동작

```text
Virtual address → Translation / attributes → CPU memory system → Cache / interconnect / device
```

- Normal memory는 일반 데이터 저장과 성능 최적화에 적합하고 Device memory는 I/O 접근의 side effect 및 ordering 요구에 대응한다. 세부 Device subtype과 허용 동작은 architecture 규격을 따른다.
- cacheability는 cache 정책을, shareability는 관련 관측자 도메인을 표현하는 attribute다. coherence와 barrier domain 선택에 관련되지만 동일 개념은 아니다.
- 동일 physical address를 서로 다른 incompatible attribute로 alias mapping하면 architecture 제약에 위배되거나 예측하기 어려운 결과를 만들 수 있다.

## 3. 세 가지 이해 사례

1. status register를 cacheable Normal memory로 매핑하면 반복 read에서 실제 상태를 올바르게 관측하지 못할 수 있다.
2. 일반 RAM을 무조건 Device memory로 설정하면 성능과 접근 특성에 영향을 준다.
3. coherent descriptor memory에서 payload와 valid flag의 publication에는 attribute뿐 아니라 적절한 memory ordering이 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

PTE/MAIR 또는 MPU attribute, mapping API, cacheability, shareability, access permission 및 DMA route를 확인한다.

## 5. 면접에서 설명하기

**질문:** volatile이면 Normal/Device memory 속성을 설정할 필요가 없는가?

**답:** 아니다. volatile은 C compiler의 접근 의미이고 실제 memory type은 CPU translation 및 system 설정의 계약이다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [08-cache-coherency](08-cache-coherency.md) · [09-mmu-iommu](09-mmu-iommu.md) · [12-memory-ordering](12-memory-ordering.md)

- <https://developer.arm.com/documentation>
- <https://docs.kernel.org/driver-api/device-io.html>

[전체 개념 목차](README.md)
