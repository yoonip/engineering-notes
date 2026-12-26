# 197. CXL.io·CXL.cache·CXL.mem — coherent device와 메모리 확장

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

CXL(Compute Express Link)은 PCIe 기반 physical connectivity를 활용해 host와 device 사이의 I/O 및 memory/coherence 관련 기능을 제공하는 규격 계열이다. protocol과 device type, version별 지원 기능을 구분한다.

## 2. 내부 구조와 동작

```text
Host CPU / memory → CXL link / switch → Device cache or device memory → Coherence/address management
```

- CXL.io는 PCIe 기반 I/O 및 discovery 기능과 관련되고 CXL.cache는 device의 host memory caching, CXL.mem은 host의 device memory 접근 등에 관련된다. 실제 device type과 version의 조합을 확인한다.
- memory expander, pooled memory 및 fabric 연결은 CXL generation과 platform capability에 따라 달라진다. local DRAM과 동일 latency, bandwidth 또는 RAS 정책을 가정하지 않는다.
- address decoding, memory region/interleave, coherency domain, device error reporting, poison, hotplug 및 isolation은 system software와 연계된다.

## 3. 세 가지 이해 사례

1. 가상의 CXL memory 128 GiB 추가는 capacity 증가의 예시이며 workload가 그 memory를 어떻게 배치하는지는 OS/NUMA policy에 따른다.
2. local memory와 CXL memory를 번갈아 접근할 때 latency 차이가 발생할 수 있으며 address placement를 구분한다.
3. device memory poison 보고 후 software가 해당 page를 어떻게 처리하는지는 platform의 RAS 계약에 따라 검증한다.

## 4. 실무에서 보는 증거와 오류 판단

protocol/device type/version, topology, region/address decoding, memory attributes, NUMA placement, RAS/error, workload 및 measured bandwidth/latency를 비교한다.

## 5. 면접에서 설명하기

**질문:** CXL은 그냥 더 빠른 PCIe SSD interface인가?

**답:** 아니다. PCIe 기반 연결을 이용하지만 device memory와 coherent access 등 별도 protocol 기능을 정의한다.

## 6. 관련 개념과 참고 자료

[60-cxl-rdma-noc](60-cxl-rdma-noc.md) · [09-mmu-iommu](09-mmu-iommu.md) · [13-pcie](13-pcie.md) · [65-ras](65-ras.md)

- <https://computeexpresslink.org/specifications/>
- <https://docs.kernel.org/driver-api/cxl/index.html>

[전체 개념 목차](README.md)
