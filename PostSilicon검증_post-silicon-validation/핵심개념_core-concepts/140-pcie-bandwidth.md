# 140. PCIe Bandwidth — GT/s·lane·encoding·payload throughput

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe data rate는 generation별 전송률(GT/s), lane 수, signaling 및 encoding 방식으로 설명한다. 이론 link capacity와 실제 application payload throughput, 단방향과 양방향 합계는 다르다.

## 2. 내부 구조와 동작

```text
Lane rate × lane count × coding efficiency → Link capacity → Protocol overhead / stalls → Payload throughput
```

- Gen1/2의 8b/10b, Gen3/4/5의 128b/130b, Gen6의 PAM4 및 Flit/FEC 기반 전송 구조를 구분한다. Gen6의 표기 GT/s를 NRZ baud와 단순 동일시하지 않는다.
- Gen2 x2의 단방향 coding 이후 이론 상한은 5×2×0.8/8=1 GB/s다. Gen3 x4의 단순 coding 이후 상한은 8×4×128/130/8≈3.938 GB/s다.
- TLP header, packet size, flow control, read completion, replay, DMA engine, host memory 및 software overhead 때문에 실제 payload rate는 낮아진다.

## 3. 세 가지 이해 사례

1. Gen2 x2에서 H2C와 C2H를 동시에 측정할 때 단방향 값과 양방향 합계를 명확히 한다.
2. 4 KiB transaction의 latency가 높으면 작은 transfer throughput은 link peak보다 크게 낮을 수 있다.
3. 속도는 Gen2인데 negotiated width가 x1이라면 기대 x2 capacity의 절반이라는 단순 상한 차이가 생긴다.

## 4. 실무에서 보는 증거와 오류 판단

negotiated generation/width, coding mode, direction, payload bytes, elapsed time, block size, outstanding 및 errors를 명시한다.

## 5. 면접에서 설명하기

**질문:** GT/s와 GB/s는 같은 단위인가?

**답:** 아니다. GT/s는 전송률이고 GB/s는 byte 처리율이다. signaling, encoding, lane 수와 overhead를 고려해 환산한다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [16-serdes](16-serdes.md) · [132-pcie-tlp-dllp](132-pcie-tlp-dllp.md) · [63-performance-profiling](63-performance-profiling.md)

- <https://pcisig.com/specifications>
- <https://pcisig.com/faq>

[전체 개념 목차](README.md)
