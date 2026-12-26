# 207. volatile·atomic·Compiler Barrier — C와 하드웨어 순서

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

volatile, C atomics, compiler barrier 및 CPU/device barrier는 서로 다른 계층의 도구다. 저수준 software에서 이들을 혼동하면 register 접근 누락, data race 또는 device ordering 문제가 발생할 수 있다.

## 2. 내부 구조와 동작

```text
C source → Compiler ordering → ISA instruction / barrier → Memory system / device visibility
```

- volatile-qualified object의 접근은 C 구현의 관측 가능한 접근 규칙과 관련되며 일반적인 thread synchronization 또는 atomic RMW 보장이 아니다.
- C atomic operation은 atomicity와 지정된 memory order를 제공한다. release/acquire의 효과는 적절히 연결된 atomic operation과 언어 memory model에서 정의된다.
- compiler barrier는 compiler의 특정 재배치를 제한하지만 hardware barrier를 자동 생성하지 않을 수 있다. CPU memory barrier 및 DMA/MMIO accessor는 architecture·OS 계약을 따로 만족해야 한다.

## 3. 세 가지 이해 사례

1. volatile uint32_t counter의 counter++는 원자적 증가를 보장하지 않는다.
2. inline asm의 memory clobber는 compiler에 memory side effect를 알릴 수 있지만 그 자체가 CPU DMB instruction은 아니다.
3. DMA descriptor 작성 후 device doorbell을 알릴 때는 일반 thread용 atomic만으로 충분하다고 가정하지 않고 DMA ordering 규칙을 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

compiler/ISA/OS/device 계층, object attribute, atomic order, barrier instruction, DMA ownership 및 actual generated code를 검토한다.

## 5. 면접에서 설명하기

**질문:** volatile을 atomic 대신 사용하면 compiler가 메모리를 순서대로 처리해 안전한가?

**답:** 아니다. volatile은 synchronization과 atomicity를 제공하지 않으며 device ordering도 별도 조건이 필요하다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [12-memory-ordering](12-memory-ordering.md) · [85-atomics-exclusive](85-atomics-exclusive.md) · [219-register-access-patterns](219-register-access-patterns.md)

- <https://docs.kernel.org/process/volatile-considered-harmful.html>
- <https://docs.kernel.org/core-api/wrappers/memory-barriers.html>

[전체 개념 목차](README.md)
