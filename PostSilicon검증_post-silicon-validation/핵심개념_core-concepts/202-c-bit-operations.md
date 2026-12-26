# 202. Bit Manipulation — mask·shift·field extraction

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

bit manipulation은 정수의 개별 bit 또는 field를 선택·설정·해제·추출하는 기법이다. C에서 bitwise operator와 logical operator의 차이 및 shift의 정의 범위를 이해해야 한다.

## 2. 내부 구조와 동작

```text
Register/value → Mask / shift → Extract or modify field → Validate width / register contract
```

- AND(&)는 mask 적용, OR(|)는 bit set, XOR(^)는 bit toggle, NOT(~)는 bit 반전을 표현한다. &&, ||, !는 논리 조건이며 의미가 다르다.
- shift count는 음수가 아니고 promoted left operand의 bit width보다 작아야 한다. signed left shift의 범위 및 C 표준 버전별 규칙을 주의하며 명시적 unsigned mask를 사용한다.
- field update의 일반적인 형태는 (old & ~mask) | ((value << shift) & mask)다. W1C·read-to-clear·동시 접근 register는 일반 RMW가 허용되지 않을 수 있다.

## 3. 세 가지 이해 사례

1. uint32_t의 bit 7 mask는 UINT32_C(1) << 7로 표현할 수 있다.
2. 가상 register 0xA5의 bit[5:4]는 (0xA5u >> 4) & 3u = 2다.
3. 32-bit operand에서 1u << 32는 유효한 shift가 아니다. field width와 shift를 먼저 검사해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

register access semantics, field range, bit numbering, unsigned width, promotion, reserved-bit policy 및 actual write value를 검토한다.

## 5. 면접에서 설명하기

**질문:** bit를 지울 때 reg &= ~mask를 항상 사용해도 되는가?

**답:** 아니다. 일반 RW register의 안전한 RMW가 가능한 경우에만 해당하며 W1C 등의 register는 다른 쓰기 규칙을 따른다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [73-instruction-endianness](73-instruction-endianness.md) · [201-c-integer-types](201-c-integer-types.md) · [219-register-access-patterns](219-register-access-patterns.md)

- <https://www.open-std.org/jtc1/sc22/wg14/>
- <https://docs.kernel.org/driver-api/device-io.html>

[전체 개념 목차](README.md)
