# 201. C Integer Types — 정수 폭·부호·promotion

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

C의 정수형은 값의 범위, 부호 및 변환 규칙을 갖는다. 하드웨어 register, protocol field, binary format에서는 명시적 bit width와 arithmetic semantics가 특히 중요하다.

## 2. 내부 구조와 동작

```text
Input operands → Integer promotion → Usual arithmetic conversions → Operation → Assignment conversion
```

- uint8_t/uint16_t/uint32_t/uint64_t는 해당 exact-width type이 구현에 존재할 때 사용한다. size_t는 object size, uintptr_t는 지원되는 경우 pointer representation을 담을 수 있는 unsigned type이다.
- 작은 정수형은 연산에서 int 또는 unsigned int 등으로 promotion될 수 있다. signed/unsigned 혼합 비교는 usual arithmetic conversions의 영향을 받는다.
- unsigned arithmetic은 해당 type의 modulus로 wrap하지만 signed overflow는 C에서 undefined behavior다. 좁은 type으로 변환할 때도 range와 의도를 확인한다.

## 3. 세 가지 이해 사례

1. uint8_t a=255; a++;는 해당 unsigned 8-bit 객체에 저장할 때 0이 된다. 중간 연산 type은 promotion을 따른다.
2. 일반적인 32-bit int 환경에서 -1 < 1u는 false다. signed -1이 unsigned로 변환되는 비교의 함정이다.
3. 64-bit DMA address를 uint32_t에 cast하면 상위 bit가 손실될 수 있다. cast를 해결책으로 사용하기 전에 범위를 검사한다.

## 4. 실무에서 보는 증거와 오류 판단

type/width, signedness, expression의 promotion, conversion 전후 값, device address width 및 compiler warnings를 확인한다.

## 5. 면접에서 설명하기

**질문:** uint32_t끼리 더하면 overflow가 undefined behavior인가?

**답:** 해당 연산이 uint32_t와 같은 unsigned type에서 수행되는 일반적인 환경에서는 modulo 연산이다. 실제 promotion과 결과 type을 확인하며 signed overflow와 구분한다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [111-dma-mask-bounce](111-dma-mask-bounce.md) · [208-c-bounds-overflow](208-c-bounds-overflow.md)

- <https://www.open-std.org/jtc1/sc22/wg14/>
- <https://gcc.gnu.org/onlinedocs/>

[전체 개념 목차](README.md)
