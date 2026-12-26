# 204. C Struct Layout — alignment·padding·serialization

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

C struct는 여러 field를 묶는 aggregate type이다. compiler와 ABI는 alignment 요구를 만족하도록 field 사이 및 끝에 padding을 넣을 수 있다. 메모리 구조와 wire/binary format의 layout을 구분한다.

## 2. 내부 구조와 동작

```text
Declared fields → ABI alignment/padding → Object layout → Explicit serialization or device-defined layout
```

- sizeof(struct)는 field size의 단순 합과 다를 수 있다. offsetof 및 _Alignof 등으로 해당 target의 layout을 확인할 수 있다.
- packed attribute는 compiler extension일 수 있고 unaligned access, performance 및 portability 문제가 발생할 수 있다. 무조건 packed를 사용한다고 모든 hardware protocol layout이 해결되지는 않는다.
- C bit-field의 allocation/order, padding 및 endian은 구현에 따라 달라질 수 있다. register/protocol field는 명시적인 mask·shift 및 byte serialization으로 표현하는 것이 적절할 수 있다.

## 3. 세 가지 이해 사례

1. 일반적인 32-bit alignment에서 struct { uint8_t a; uint32_t b; }는 중간 padding 3 byte를 포함해 size 8일 수 있다. 실제 ABI 확인이 필요하다.
2. struct raw bytes를 hash하면 초기화되지 않은 padding 때문에 논리적으로 같은 값의 hash가 다를 수 있다.
3. little-endian host struct를 network protocol에 그대로 보내면 endian 및 padding 계약을 위반할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

sizeof, alignment, offsetof, explicit field widths, padding initialization, wire byte order 및 compiler ABI를 확인한다.

## 5. 면접에서 설명하기

**질문:** packed struct면 byte order도 자동으로 맞는가?

**답:** 아니다. packing은 주로 layout/alignment에 관련되고 endian과 protocol encoding은 별도다.

## 6. 관련 개념과 참고 자료

[73-instruction-endianness](73-instruction-endianness.md) · [74-abi-stack](74-abi-stack.md) · [103-ioctl-syscall-abi](103-ioctl-syscall-abi.md) · [201-c-integer-types](201-c-integer-types.md)

- <https://github.com/ARM-software/abi-aa>
- <https://gcc.gnu.org/onlinedocs/>

[전체 개념 목차](README.md)
