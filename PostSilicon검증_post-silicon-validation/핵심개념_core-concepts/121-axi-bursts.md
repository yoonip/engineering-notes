# 121. AXI Burst — AxLEN·AxSIZE·AxBURST·4KiB 경계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AXI4 burst는 한 address transaction으로 여러 data beat를 전달하는 구조다. beat 수, byte 크기, 주소 진행 방식, alignment 및 boundary가 transaction의 legal 조건을 결정한다.

## 2. 내부 구조와 동작

```text
Address + AxLEN/AxSIZE/AxBURST → Beat addresses / byte lanes → W or R beats → LAST / response
```

- AxLEN은 beat 수−1, AxSIZE는 beat당 최대 byte 수의 log2를 인코딩한다. data bus width, narrow transfer, unaligned start 및 WSTRB는 별도로 고려한다.
- FIXED는 동일 주소, INCR은 증가 주소, WRAP은 규격이 허용하는 length/alignment와 wrap boundary에 따라 주소가 순환한다. AXI4 INCR burst는 4 KiB 경계를 넘지 않아야 한다.
- WLAST/RLAST는 마지막 beat를 표시한다. beat 수와 LAST를 독립적으로 검증하고 response 및 outstanding state를 확인한다.

## 3. 세 가지 이해 사례

1. AxLEN=7, AxSIZE=2이면 8 beat×4 byte=32 byte의 정렬된 transfer 예시다.
2. 0x0FF0에서 4-byte×4 beat는 0x0FFF까지로 4 KiB 경계 내지만 5 beat면 경계를 넘는다.
3. 64-bit bus에서 4-byte narrow transfer라면 주소에 따라 유효 byte lane이 달라질 수 있다. WSTRB와 실제 주소를 함께 해석한다.

## 4. 실무에서 보는 증거와 오류 판단

AW/AR address, LEN, SIZE, BURST, beat count, WSTRB, LAST 및 response를 연결한다. unaligned/WRAP 규칙은 규격 전체 조건을 참조한다.

## 5. 면접에서 설명하기

**질문:** AxLEN=4이면 몇 beat인가?

**답:** 5 beat다. 인코딩 값이 실제 beat 수보다 1 작다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [120-axi-handshake](120-axi-handshake.md) · [122-axi-ordering](122-axi-ordering.md) · [125-axi-responses](125-axi-responses.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
