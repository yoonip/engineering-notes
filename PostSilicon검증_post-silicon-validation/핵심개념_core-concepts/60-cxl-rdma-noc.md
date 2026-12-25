# 60. Advanced Interconnect — CXL·RDMA·NoC·AMBA CHI

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

고성능 시스템에서 CPU, accelerator, memory 및 다른 node를 효율적으로 연결하는 서로 다른 interconnect 기술이다. CXL, RDMA, NoC 및 AMBA CHI는 각각 범위·계층·coherency 특성이 다르다.

## 2. 구조와 흐름

```text
CPU/accelerator ↔ On-chip fabric/NoC ↔ Memory | Host ↔ CXL device | Node ↔ RDMA NIC ↔ Network ↔ Node
```

- CXL은 PCIe 기반 물리 연결을 활용하는 규격 계열이며 CXL.io, CXL.cache, CXL.mem 등의 protocol 기능을 정의한다. 실제 device와 version에 따라 지원 조합이 다르다.
- RDMA는 원격 메모리에 대한 직접 데이터 이동을 지원하는 기술 계열이다. memory registration, queue pair, completion, access permission 및 transport에 따라 동작한다. CPU cache coherence와 동일한 보장은 아니다.
- NoC(Network-on-Chip)는 on-chip traffic을 packet/flit, router, routing 및 flow control 등의 방식으로 처리할 수 있는 구조다. AMBA CHI는 coherent interconnect를 위한 protocol이며 request, snoop, response 등의 transaction 규칙을 다룬다.

## 3. 이해를 돕는 사례

1. CXL memory expansion으로 주소 공간이 늘어도 local DRAM과 latency 및 bandwidth가 동일하다고 가정할 수 없다.
2. RDMA write completion의 의미와 원격 application이 payload를 사용할 수 있는 시점은 transport 및 synchronization contract에 따라 구분해야 한다.
3. NoC에서 특정 traffic class가 집중되면 head-of-line blocking, credit 부족 또는 arbitration에 따른 latency 변화가 나타날 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- topology, protocol/version, coherency domain, address ownership, transaction/credit, ordering, error response 및 congestion을 구분한다.
- 지원되지 않는 CXL·RDMA·CHI 기능을 보유 FPGA 보드에서 실물 검증했다고 표시하지 않는다.

## 5. 스스로 설명하기

**질문:** CXL과 RDMA는 모두 메모리 접근이므로 같은 기술인가?

**답:** 아니다. CXL은 host/device 및 memory 관련 연결·coherency protocol 계열이고 RDMA는 network상의 원격 메모리 데이터 이동을 위한 기술 계열이다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [09-mmu-iommu](09-mmu-iommu.md) · [13-pcie](13-pcie.md) · [14-axi-amba](14-axi-amba.md)

- [CXL Consortium specifications](https://computeexpresslink.org/specifications/)
- [Linux RDMA/InfiniBand documentation](https://docs.kernel.org/infiniband/index.html)
- [Arm AMBA specifications](https://www.arm.com/architecture/system-architectures/amba/amba-specifications)

[전체 개념 목차](README.md)
