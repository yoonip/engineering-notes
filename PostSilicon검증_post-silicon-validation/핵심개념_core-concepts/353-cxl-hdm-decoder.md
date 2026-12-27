# 353. CXL HDM Decoder — Host Physical Address와 Device Physical Address

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

CXL Host-Managed Device Memory(HDM) decoder는 지원 CXL fabric에서 host physical address(HPA)의 request를 적절한 port/device로 전달하고 endpoint에서 device physical address(DPA)와 연결하는 데 관여한다. region/interleave 구성은 system memory mapping의 일부다.

## 2. 내부 구조와 동작

```text
HPA range → Root/port routing decoder → Endpoint HDM decode → DPA/media → Response
```

- root/host bridge, switch port 및 endpoint decoder는 topology 내 역할이 다를 수 있다. routing-only decoder와 endpoint의 address translation을 구분한다.
- interleave granularity 및 ways, target list, region size와 address ranges는 서로 일치해야 한다. 모든 CXL device가 같은 memory type 또는 decoder capability를 제공하는 것은 아니다.
- region enable/commit 및 teardown에는 ordering, allocation 및 OS memory lifecycle 조건이 있다. online memory를 임의로 decoder에서 제거하면 안 된다.

## 3. 세 가지 이해 사례

1. 가상 두 endpoint의 256-byte granularity interleave에서는 host range의 연속 chunk가 두 device로 분산될 수 있다. 실제 mapping rule은 지원 decoder 설정을 따른다.
2. CXL region은 구성되었지만 OS memory block이 offline이면 일반 allocator가 즉시 사용할 수 없을 수 있다.
3. device error의 DPA를 system address로 연결하려면 해당 region과 decoder/interleave 정보를 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

topology, decoder capabilities/ranges, HPA/DPA translation, interleave ways/granularity, region state, memory online state, poison/error reporting을 비교한다.

## 5. 면접에서 설명하기

**질문:** CXL memory device가 열거되면 해당 용량이 즉시 system RAM에 추가되는가?

**답:** 아니다. 지원 region/decoder 설정, OS memory policy 및 online lifecycle이 필요할 수 있다.

## 6. 관련 개념과 참고 자료

[197-cxl-memory](197-cxl-memory.md) · [241-numa-memory](241-numa-memory.md) · [255-memory-hotplug](255-memory-hotplug.md) · [272-dram-address-mapping](272-dram-address-mapping.md)

- <https://docs.kernel.org/driver-api/cxl/theory-of-operation.html>
- <https://computeexpresslink.org/specifications/>

[전체 개념 목차](README.md)
