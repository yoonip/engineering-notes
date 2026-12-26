# 192. Floating Point — IEEE 754·rounding·NaN·Inf

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

floating-point representation은 제한된 bit 수로 넓은 수치 범위를 표현한다. sign, exponent, significand, rounding 및 special value의 동작은 representation과 operation 규격에 의해 결정된다. 실수의 수학적 연산과 유한 precision 연산은 다르다.

## 2. 내부 구조와 동작

```text
Real input → Floating-point encode → Arithmetic / rounding → Result / exception flags
```

- IEEE 754 계열 binary formats는 normal/subnormal, signed zero, infinity 및 NaN 등의 표현을 포함한다. FP16/BF16/FP32의 exponent와 fraction 폭 및 지원 semantics는 각각 다르다.
- round-to-nearest-even 등 rounding mode, fused multiply-add(FMA), denormal handling, flush-to-zero 및 exception 정책은 결과 비교에 영향을 준다.
- floating-point addition은 일반적으로 associativity가 보장되지 않는다. parallel reduction의 순서와 accumulator precision 차이는 bitwise mismatch를 만들 수 있다.

## 3. 세 가지 이해 사례

1. binary32는 일반적인 1 sign, 8 exponent, 23 fraction bit 형식이다. bfloat16은 대표적으로 1/8/7이며 IEEE binary16과 다르다.
2. (a+b)+c와 a+(b+c)의 결과가 유한 precision에서 달라질 수 있다. reference와 DUT의 허용 reduction order를 확인한다.
3. NaN 비교를 단순 x==y로 수행하면 NaN의 IEEE 비교 의미 때문에 예상과 다른 판정을 낼 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

data format, rounding, special-value policy, subnormal 지원, FMA/reduction ordering, absolute/relative/ULP tolerance 및 expected exception을 정의한다.

## 5. 면접에서 설명하기

**질문:** floating-point 연산은 항상 bitwise 동일 결과가 나와야 하는가?

**답:** 사양이 그렇게 요구할 때는 그렇지만 연산 순서·정밀도·rounding이 허용 범위에서 다를 수 있는 시스템에서는 정의된 tolerance와 특수값 정책으로 비교한다.

## 6. 관련 개념과 참고 자료

[22-compiler-toolchain](22-compiler-toolchain.md) · [58-gpu-npu](58-gpu-npu.md) · [191-quantization](191-quantization.md) · [195-accelerator-reference](195-accelerator-reference.md)

- <https://standards.ieee.org/ieee/754/6210/>
- <https://docs.nvidia.com/cuda/floating-point/>

[전체 개념 목차](README.md)
