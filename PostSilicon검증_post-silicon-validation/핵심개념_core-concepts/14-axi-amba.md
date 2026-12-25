# 14. AMBA AXI — SoC 버스와 handshake

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

AXI는 AMBA 인터커넥트 프로토콜 중 하나로 CPU, DMA, 메모리, 주변장치를 연결한다. AXI4는 burst와 여러 outstanding transaction을 지원하고 AXI4-Lite는 단순 register 접근에 적합하다. AXI4-Stream은 주소 없는 streaming 데이터 전송이다.

## 2. 구조와 흐름

```text
AXI4: AW + W → B | AR → R | Transfer on VALID && READY at clock edge
```

- AW(write address), W(write data), B(write response), AR(read address), R(read data)는 독립 채널이다. 전송은 해당 채널의 VALID와 READY가 동시에 참인 클록 경계에서 성립한다.
- source는 destination의 READY를 기다린 뒤에만 VALID를 내는 방식으로 의존해서는 안 된다. VALID가 올라간 뒤 handshake 전까지 payload와 관련 control을 안정적으로 유지한다.
- AXI4 burst의 beat 수는 AxLEN+1, beat 크기는 2^AxSIZE byte다. WSTRB는 write byte lane을 표시하고 INCR burst는 4 KiB 주소 경계를 넘지 않아야 한다. ordering 및 ID의 조건은 규격을 따른다.

## 3. 이해를 돕는 사례

1. 64-bit data bus에서 AxSIZE=3이면 beat당 8 byte, AxLEN=3이면 4 beat로 총 32 byte다(정렬된 전체 byte transfer 예시).
2. VALID=1, READY=0인 동안 WDATA가 바뀌면 아직 전송되지 않은 beat가 변하므로 프로토콜 위반이다.
3. 0x0FF0에서 8 byte × 4 beat인 INCR burst는 4 KiB 경계를 넘으므로 분할해야 한다. 단순히 길이가 짧다고 합법인 것은 아니다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- AW와 W가 같은 cycle에 항상 도착한다고 가정하지 않는다. handshake count, WLAST/RLAST, address, byte strobe, response 및 outstanding ID를 관측한다.
- ILA의 파형에서 신호가 한 cycle 밀려 보이는 현상과 실제 handshake 위반을 구분한다.

## 5. 스스로 설명하기

**질문:** AXI에서 READY가 낮은 것은 항상 오류인가?

**답:** 아니다. 수신 측 backpressure는 정상 기능이다. VALID/payload 유지, 진행성 요구, timeout 조건을 함께 봐야 한다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [10-dma](10-dma.md) · [19-cdc-rdc](19-cdc-rdc.md) · [34-rtl](34-rtl.md)

- [Arm AMBA specifications](https://www.arm.com/architecture/system-architectures/amba/amba-specifications)

[전체 개념 목차](README.md)
