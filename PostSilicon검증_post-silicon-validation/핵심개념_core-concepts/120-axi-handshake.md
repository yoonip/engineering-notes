# 120. AXI VALID/READY — handshake·stall·backpressure

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AXI 채널의 전송은 clock edge에서 VALID와 READY가 모두 asserted인 경우에 성립한다. VALID/READY는 서로 독립적인 흐름 제어 신호이며 READY 지연 자체는 정상적인 backpressure일 수 있다.

## 2. 내부 구조와 동작

```text
cycle 0: VALID=1 READY=0 payload=A (stall) → cycle 1: 1/0 A → cycle 2: 1/1 A (one transfer)
```

- source는 transfer가 가능하다는 VALID를 READY에 의존해 지연시키지 않는다. VALID를 assert한 후 handshake까지 payload/control을 안정적으로 유지한다.
- destination은 처리 가능 여부에 따라 READY를 제어할 수 있다. combinational path 제한 및 timing 요구를 protocol spec과 구현에서 확인한다.
- 채널별 handshake와 transaction 완료는 별개다. AW/W/B, AR/R 또는 AXI-Stream의 TKEEP/TLAST 등 해당 channel의 의미를 같이 확인한다.

## 3. 세 가지 이해 사례

1. VALID=1, READY=0이 4 cycle 지속되고 다음 edge에 READY=1이면 그 전송은 1회다. 5회 전송이 아니다.
2. stall 중 WDATA가 A에서 B로 바뀌면 이전 payload가 전송되지 않았으므로 stability 위반이다.
3. ILA 파형에서 READY가 늦게 올라가더라도 VALID와 payload가 유지되고 요구 timeout을 만족하면 기능 오류가 아닐 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

clock edge 기준 handshake count, VALID/payload stability, latency 요구, reset, source/destination 상태 및 scoreboard를 비교한다.

## 5. 면접에서 설명하기

**질문:** READY가 항상 1이어야 AXI가 정상인가?

**답:** 아니다. READY는 backpressure를 허용하기 위한 신호다. protocol stability 및 progress 요구 충족 여부를 평가한다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [34-rtl](34-rtl.md) · [36-formal-verification](36-formal-verification.md) · [128-fifo-flow-control](128-fifo-flow-control.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
