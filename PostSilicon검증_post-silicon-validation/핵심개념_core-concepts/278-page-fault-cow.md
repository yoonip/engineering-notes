# 278. Page Fault & Copy-on-Write — 정상 fault와 비정상 fault

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

page fault는 접근에 필요한 translation 또는 권한 조건이 충족되지 않을 때 발생하는 CPU exception이다. OS는 demand paging, lazy allocation 또는 copy-on-write(COW) 등 정상적인 memory 관리 작업을 수행하거나 잘못된 접근을 처리할 수 있다.

## 2. 내부 구조와 동작

```text
Memory access → Translation/permission fault → Kernel handler → Resolve mapping or reject → Resume/signal
```

- minor fault와 major fault 등의 OS 계수는 fault를 해결하는 데 필요한 작업의 특성에 관련된다. 정확한 counter 정의를 사용한다.
- COW는 여러 process/mapping이 data page를 공유하다가 write 시 필요한 private copy를 만드는 방식이다. initial read-only mapping과 write fault는 의도된 동작일 수 있다.
- invalid address, protection violation, allocation failure 및 device external abort의 원인과 복구 가능성이 다르다. kernel/user context 및 fault syndrome을 확인한다.

## 3. 세 가지 이해 사례

1. fork 이후 parent와 child가 같은 memory 내용을 읽고 각자 write할 때 private page copy가 만들어질 수 있다.
2. 새로운 anonymous mapping을 처음 접근할 때 lazy allocation 때문에 fault latency가 발생할 수 있다.
3. 사용자 pointer가 mapping되지 않은 주소를 접근하면 정상적인 demand paging으로 해결되지 않고 signal 등이 전달될 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

fault address/type, PTE/VMA, process context, access direction, permission, kernel log 및 fault counter를 대조한다.

## 5. 면접에서 설명하기

**질문:** Page fault 횟수가 0이어야 정상적인 시스템인가?

**답:** 아니다. demand paging과 COW 등 정상 memory management에서도 fault가 발생할 수 있다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [75-exception-syndrome](75-exception-syndrome.md) · [80-page-tables-tlb](80-page-tables-tlb.md) · [102-mmap-userspace](102-mmap-userspace.md)

- <https://docs.kernel.org/mm/page_tables.html>
- <https://man7.org/linux/man-pages/man2/mmap.2.html>

[전체 개념 목차](README.md)
