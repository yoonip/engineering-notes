# 255. Memory Hotplug·Hotremove — 동적 메모리 상태와 migration

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

memory hotplug는 운영 중 지원 memory region을 OS에 추가하거나 사용 가능 상태로 전환하는 기능이다. hot-remove는 해당 영역의 사용을 중단하고 필요시 제거하는 과정으로, hardware discovery와 page migration 및 resource lifecycle이 연계된다.

## 2. 내부 구조와 동작

```text
Memory device discovery → Add memory blocks → Online pages → Use → Offline/migrate → Remove
```

- memory block의 존재와 online 상태는 별개다. zone policy, movable/unmovable allocation, reserved range 및 device memory type을 확인한다.
- offline 과정은 해당 영역의 page를 이동시키거나 사용을 종료해야 할 수 있다. pinned page, page table, kernel object 등 unmovable allocation은 제거를 제한할 수 있다.
- CXL memory나 virtualization 등 지원 환경의 추가/제거 정책은 platform capability 및 software configuration에 따라 다르다. 실패 시 기존 resource의 consistency를 유지해야 한다.

## 3. 세 가지 이해 사례

1. memory region이 발견되었어도 offline이면 일반 allocator가 사용할 수 없는 경우가 있다.
2. long-term DMA pin이 해당 memory의 migration을 막으면 offline operation이 실패할 수 있다.
3. memory capacity 증가 이후 workload의 allocation node와 memory latency가 달라질 수 있어 functional result와 performance를 구분한다.

## 4. 실무에서 보는 증거와 오류 판단

physical resource range, memory block/node/zone, online state, pin/migration state, failure errno, memory policy 및 workload impact를 기록한다.

## 5. 면접에서 설명하기

**질문:** memory hot-remove가 실패하면 해당 memory chip이 불량인가?

**답:** 아니다. page 이동 불가, resource usage, platform 정책 등 정상적인 제한일 수 있다.

## 6. 관련 개념과 참고 자료

[101-page-allocator-slab](101-page-allocator-slab.md) · [197-cxl-memory](197-cxl-memory.md) · [241-numa-memory](241-numa-memory.md) · [243-page-pinning](243-page-pinning.md)

- <https://docs.kernel.org/admin-guide/mm/memory-hotplug.html>

[전체 개념 목차](README.md)
