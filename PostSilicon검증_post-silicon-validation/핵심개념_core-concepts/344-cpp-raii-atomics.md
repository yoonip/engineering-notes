# 344. C++ RAII & Atomics — 자원 수명과 동시성 설계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

C++의 RAII(Resource Acquisition Is Initialization)는 resource lifetime을 object lifetime과 연계하여 정상/오류 경로에서 cleanup을 일관되게 수행하도록 돕는 idiom이다. C++ memory model과 atomic은 concurrent software contract를 제공한다.

## 2. 내부 구조와 동작

```text
Construct/acquire resource → Owned object → Scoped use / asynchronous operation → Explicit quiesce if required → Destructor/release
```

- RAII는 memory, file descriptor, lock 등의 release를 destructor에 연결할 수 있다. destructor가 hardware transaction 중단을 자동 보장하지는 않으므로 async lifecycle을 설계해야 한다.
- unique_ptr/shared_ptr 등은 ownership과 reference management를 지원하지만 raw device pointer, DMA mapping 및 callback lifetime의 계약은 별도다.
- std::atomic과 mutex는 language synchronization을 제공한다. C++ atomic operation 및 memory_order를 architecture/MMIO/DMA ordering과 혼동하지 않는다.

## 3. 세 가지 이해 사례

1. RAII wrapper가 mapped buffer를 해제하기 전에 device completion을 확인하도록 설계할 수 있다.
2. exception 또는 early return에서 lock guard가 unlock되어도 hardware register sequence가 중간 상태로 남을 수 있으므로 device rollback/cleanup이 필요하다.
3. shared_ptr의 reference count가 thread-safe라고 해서 pointee의 모든 member 접근이 thread-safe인 것은 아니다.

## 4. 실무에서 보는 증거와 오류 판단

ownership/move/copy rules, destructor and error path, callback reference, quiesce, atomic ordering, device mapping 및 exception policy를 검토한다.

## 5. 면접에서 설명하기

**질문:** RAII를 쓰면 비동기 DMA의 use-after-free 위험이 완전히 없어지는가?

**답:** 아니다. 실제 hardware ownership이 끝난 뒤 release하도록 wrapper의 contract를 설계해야 한다.

## 6. 관련 개념과 참고 자료

[45-race-conditions](45-race-conditions.md) · [205-c-object-lifetime](205-c-object-lifetime.md) · [209-c-error-cleanup](209-c-error-cleanup.md) · [343-rust-systems-ffi](343-rust-systems-ffi.md)

- <https://isocpp.org/>
- <https://en.cppreference.com/w/cpp/atomic>

[전체 개념 목차](README.md)
