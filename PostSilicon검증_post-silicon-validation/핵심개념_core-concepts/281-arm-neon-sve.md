# 281. Arm NEON·SVE·SVE2 — 벡터 연산의 실행 계약

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SIMD는 하나의 instruction으로 여러 element의 연산을 표현하는 기술이다. Arm Advanced SIMD(NEON), SVE 및 SVE2는 지원 architecture/feature 및 vector programming model이 서로 다른 extension이다.

## 2. 내부 구조와 동작

```text
Scalar/tensor data → Vector loads → SIMD/SVE computation + predicates → Vector stores → Reference comparison
```

- NEON은 AArch64에서 128-bit vector register 기반 연산을 제공한다. SVE는 구현별 vector length와 vector-length-agnostic programming model을 지원하는 extension이다.
- predication은 일부 lane만 유효한 연산을 수행하도록 표현할 수 있다. tail 처리, inactive lane semantics, alignment 및 memory access 범위를 확인한다.
- compiler auto-vectorization과 explicit intrinsics는 generated instruction 및 arithmetic/rounding semantics에 영향을 준다. runtime feature discovery와 target support를 확인한다.

## 3. 세 가지 이해 사례

1. 17개 32-bit element를 4-lane SIMD로 처리할 때 마지막 1개 element의 안전한 tail 처리가 필요하다.
2. SVE의 vector length를 고정값으로 가정한 software는 다른 지원 core에서 logical loop 범위를 잘못 처리할 수 있다.
3. scalar reference와 vector output의 floating-point 결과가 다르면 reduction order, FMA 및 rounding 정책을 먼저 비교한다.

## 4. 실무에서 보는 증거와 오류 판단

ISA feature, vector length, element type, predicate/tail handling, compiler flags, generated code, numerical oracle 및 performance counters를 확인한다.

## 5. 면접에서 설명하기

**질문:** SVE는 NEON binary를 항상 그대로 더 넓게 실행하는 기능인가?

**답:** 아니다. 별도의 instruction extension 및 programming model이며 compiler/runtime과 CPU support가 필요하다.

## 6. 관련 개념과 참고 자료

[02-arm-architecture](02-arm-architecture.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [192-floating-point](192-floating-point.md) · [218-isa-comparison](218-isa-comparison.md)

- <https://developer.arm.com/Architectures>
- <https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/sve2>

[전체 개념 목차](README.md)
