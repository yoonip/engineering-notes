# 208. Bounds & Integer Overflow — 길이·주소·크기 검증

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

buffer length, offset, allocation size 및 address arithmetic은 hardware/software 경계에서 검증되어야 한다. overflow 이후의 값만 검사하면 잘못된 작은 범위로 wrap되어 memory safety나 DMA integrity 문제가 생길 수 있다.

## 2. 내부 구조와 동작

```text
Untrusted length/count/address → Validate ranges before arithmetic → Compute safe size/end → Access or reject
```

- offset+len≤size의 직접 합산은 overflow 가능성을 고려한다. unsigned 범위에서 offset≤size && len≤size−offset 같은 형태는 합산 이전의 경계 검사를 표현한다.
- count×element_size는 곱셈 전에 count≤SIZE_MAX/element_size 등의 조건을 확인할 수 있다. zero size와 signed→unsigned 변환을 별도로 처리한다.
- device range는 address width, mapped aperture, alignment, maximum transfer 및 boundary requirement와 함께 검사한다. CPU buffer 범위가 device의 허용 범위와 항상 같지는 않다.

## 3. 세 가지 이해 사례

1. size=4096, offset=4090, len=6은 해당 단순 범위의 마지막 byte까지 유효하다. len=7은 초과한다.
2. UINT32_MAX 근처의 offset+len이 wrap되면 작은 양수로 보일 수 있어 end 검사만으로는 부족하다.
3. 음수 length를 size_t로 cast하면 큰 unsigned 값이 될 수 있으므로 원래 입력의 범위를 먼저 검증한다.

## 4. 실무에서 보는 증거와 오류 판단

input type, maximum, checked arithmetic, alignment, actual mapped length, device limits, rejected case 및 expected errno를 확인한다.

## 5. 면접에서 설명하기

**질문:** unsigned wrap이 정의되어 있으면 bounds 계산에서도 안전한가?

**답:** 아니다. modulo 결과는 정의돼도 의도한 수학적 범위를 만족하지 않을 수 있으므로 사전 검사해야 한다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [103-ioctl-syscall-abi](103-ioctl-syscall-abi.md) · [121-axi-bursts](121-axi-bursts.md) · [201-c-integer-types](201-c-integer-types.md)

- <https://www.open-std.org/jtc1/sc22/wg14/>
- <https://docs.kernel.org/core-api/kernel-api.html>

[전체 개념 목차](README.md)
