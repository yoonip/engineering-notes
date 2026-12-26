# 83. Memory Consistency & Litmus Tests — 메모리 모델의 관찰 결과

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

memory consistency model은 여러 CPU/thread가 memory operation을 실행할 때 허용되는 관측 결과를 정의한다. litmus test는 작은 concurrent program의 결과 조합을 통해 ordering 규칙을 설명하는 도구다.

## 2. 내부 구조와 동작

```text
Initial shared state → Concurrent operations → Observed outcomes → Allowed/forbidden under model
```

- store buffering(SB), message passing(MP), load buffering 등의 litmus pattern은 특정 ordering 문제를 분리한다. CPU ISA model과 C/C++ language model은 별도로 해석해야 한다.
- happens-before는 언어 수준 동기화 관계를 설명한다. plain non-atomic 변수의 data race를 이용한 실험은 C의 undefined behavior 때문에 ISA 실험과 구별된다.
- Linux Kernel Memory Model(LKMM)은 커널의 동기화 primitive와 ordering을 모델링한다. herd 계열 도구의 model과 input 조건을 명시한다.

## 3. 세 가지 이해 사례

1. SB 예: atomic x=y=0에서 T0: x=1; r0=y, T1: y=1; r1=x를 relaxed로 접근하면 model에 따라 r0=r1=0이 허용될 수 있다.
2. MP 예: payload write 후 release flag를 publish하고 acquire flag를 관찰한 consumer는 적절한 조건에서 payload를 읽을 수 있다.
3. 같은 litmus test에서 forbidden outcome이 한 번도 관측되지 않았어도 model이 허용하지 않는다는 증명은 아니다.

## 4. 실무에서 보는 증거와 오류 판단

language/ISA/LKMM 중 대상 model, atomic mode, initial state, outcome 및 barrier를 명시한다. 실제 반복 시험과 formal model enumeration을 구분한다.

## 5. 면접에서 설명하기

**질문:** x86 host에서 드문 ordering 오류가 안 보이면 Arm에서도 안전한가?

**답:** 아니다. ISA 및 compiler ordering 계약이 다르고 관측한 결과의 범위도 제한적이다.

## 6. 관련 개념과 참고 자료

[12-memory-ordering](12-memory-ordering.md) · [72-out-of-order](72-out-of-order.md) · [85-atomics-exclusive](85-atomics-exclusive.md) · [45-race-conditions](45-race-conditions.md)

- <https://docs.kernel.org/dev-tools/lkmm/index.html>
- <https://github.com/herd/herdtools7>

[전체 개념 목차](README.md)
