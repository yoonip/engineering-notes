# 343. Rust Systems Programming & FFI — 소유권과 C 경계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Rust의 ownership/borrowing 및 type system은 많은 memory-safety 규칙을 compile time에 검사하도록 돕는다. low-level driver, MMIO 및 C FFI에서는 unsafe boundary와 외부 hardware/runtime contract를 명확히 관리해야 한다.

## 2. 내부 구조와 동작

```text
Safe Rust interface → Validate/lifetime model → Narrow unsafe/FFI boundary → C API/MMIO/device → Return checked result
```

- ownership, borrow lifetime 및 Send/Sync는 Rust language의 memory/concurrency contract에 관련된다. compiler가 device DMA의 비동기 상태까지 자동으로 알고 있는 것은 아니다.
- unsafe는 일부 저수준 operation을 허용하지만 Rust의 validity, aliasing, lifetime 및 data-race 규칙을 무효화하지 않는다. unsafe code를 작은 검증 가능한 boundary로 캡슐화한다.
- C FFI는 extern ABI, repr(C), type width/layout, callback lifetime, pointer ownership 및 error semantics를 맞춰야 한다. volatile access와 atomic/barrier는 C와 마찬가지로 구분한다.

## 3. 세 가지 이해 사례

1. Rust object가 drop된 후 device가 DMA를 계속 수행하면 ownership만으로 실제 hardware memory corruption을 방지할 수 없다.
2. repr(Rust) struct의 memory layout을 C descriptor로 직접 해석하면 ABI 계약이 맞지 않을 수 있다.
3. safe wrapper는 offset/length, alignment, resource identity와 device completion을 확인하고 내부 unsafe code의 precondition을 명시할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

Rust/compiler target, FFI ABI/layout, unsafe preconditions, allocation/drop lifetime, synchronization, DMA mapping, error contract 및 generated instructions를 검토한다.

## 5. 면접에서 설명하기

**질문:** Rust를 쓰면 저수준 hardware validation bug가 사라지는가?

**답:** 아니다. language-level safety는 도움이 되지만 device protocol, ordering, physical timing 및 unsafe/FFI 계약은 별도다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [204-c-struct-layout](204-c-struct-layout.md) · [205-c-object-lifetime](205-c-object-lifetime.md) · [207-volatile-atomic-barrier](207-volatile-atomic-barrier.md)

- <https://doc.rust-lang.org/reference/>
- <https://doc.rust-lang.org/nomicon/ffi.html>

[전체 개념 목차](README.md)
