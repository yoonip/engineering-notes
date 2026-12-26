# 203. C Pointer & Array — 주소·인덱스·포인터 연산

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

pointer는 C 추상 machine에서 object 또는 function을 가리키는 값이다. 배열의 주소와 pointer arithmetic은 element type 및 object lifetime에 의해 제한된다. 숫자 주소와 물리·DMA 주소를 혼용하지 않는다.

## 2. 내부 구조와 동작

```text
Object / array → Pointer + element offset → Valid object access → Value
```

- T*에 n을 더하면 일반적으로 n×sizeof(T) byte에 해당하는 element 이동을 표현한다. pointer arithmetic은 동일 array 및 one-past 위치 범위에서 정의되며 one-past를 역참조할 수 없다.
- 배열은 많은 expression에서 첫 element pointer로 변환되지만 sizeof(array) 등 예외가 있다. 함수 parameter의 array 선언은 일반적으로 pointer parameter로 조정된다.
- NULL, dangling, uninitialized pointer 및 잘못된 alignment는 다른 오류 유형이다. device MMIO는 플랫폼이 정의한 접근 API를 사용한다.

## 3. 세 가지 이해 사례

1. uint32_t a[4]에서 a+2는 세 번째 element를 가리키며 가정된 4-byte element에서 base+8 byte에 해당한다.
2. 함수 parameter uint8_t buf[]에서 sizeof(buf)는 array의 전체 길이를 주지 않는다. length를 별도 전달한다.
3. CPU virtual pointer를 정수로 cast한다고 device-visible DMA address가 만들어지지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

object bounds, pointer type, lifetime, alignment, length, mapping/address space 및 access direction을 명시한다.

## 5. 면접에서 설명하기

**질문:** pointer 값이 0x1000이면 물리 주소도 0x1000인가?

**답:** 아니다. 실행 환경의 address space와 mapping에 따라 달라지며 C pointer 값 자체가 PA/IOVA를 의미하지 않는다.

## 6. 관련 개념과 참고 자료

[09-mmu-iommu](09-mmu-iommu.md) · [102-mmap-userspace](102-mmap-userspace.md) · [110-linux-dma-api](110-linux-dma-api.md) · [205-c-object-lifetime](205-c-object-lifetime.md)

- <https://www.open-std.org/jtc1/sc22/wg14/>
- <https://docs.kernel.org/core-api/dma-api-howto.html>

[전체 개념 목차](README.md)
