# 126. ACE·ACP·Coherent Port — CPU와 가속기의 캐시 일관성

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

coherent interconnect는 CPU cache 및 지원되는 다른 master 사이에서 data coherence를 제공하기 위한 protocol과 system 구성이다. ACE/ACE-Lite, CHI 및 Zynq의 ACP 등은 같은 이름의 범용 기능이 아니므로 각 구현을 구분한다.

## 2. 내부 구조와 동작

```text
CPU caches ↔ Coherence controller/fabric ↔ Coherent master | Noncoherent master ↔ Memory controller
```

- ACE는 snoop 등 coherent transaction을 정의하는 AMBA 계열 interface다. ACE-Lite는 특정 I/O coherence 용도에 사용되는 등 기능 범위가 다르다.
- Zynq-7000 ACP(Accelerator Coherency Port)는 PS cache coherence에 관련된 PL master 연결 경로를 제공한다. HP 포트와 주소·attribute·snoop 조건은 TRM을 기준으로 확인한다.
- coherent path도 buffer lifetime, CPU/device ownership 및 memory ordering을 필요로 한다. 적절한 transaction attributes와 software mapping이 중요하다.

## 3. 세 가지 이해 사례

1. 같은 데이터 버퍼에서 noncoherent route와 coherent route의 관측 차이가 생기면 cache policy, attributes 및 sync 여부를 비교한다.
2. ACP를 사용한다고 모든 register access가 cacheable하거나 모든 DMA가 자동 안전해지는 것은 아니다.
3. CPU가 descriptor의 valid bit를 너무 일찍 공개하면 coherent 경로에서도 device가 미완성 descriptor를 읽을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

interconnect topology, port, transaction attribute, cache state, DMA mapping, ownership 및 barrier를 검토한다.

## 5. 면접에서 설명하기

**질문:** HP와 ACP의 차이는 단순 bandwidth 차이인가?

**답:** 아니다. Zynq-7000에서는 연결 경로와 cache coherence 지원 방식의 차이도 중요한 요소다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [10-dma](10-dma.md) · [14-axi-amba](14-axi-amba.md) · [82-coherence-protocols](82-coherence-protocols.md)

- <https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM>
- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
