# 123. AXI4-Lite — 단순 레지스터 접근 프로토콜

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AXI4-Lite는 control/status register와 같은 단순 memory-mapped 접근을 위한 AXI4 계열의 경량 interface다. burst 없이 single-beat transaction을 사용하며 AW/W/B 및 AR/R의 독립 handshake는 유지한다.

## 2. 내부 구조와 동작

```text
CPU MMIO → AW + W (independent) → Register update + B | AR → Register data + R
```

- AW와 W의 도착 순서는 서로 다를 수 있으므로 slave는 각각 수락된 정보를 올바르게 결합해야 한다. 둘이 같은 cycle에만 도착한다고 가정하면 안 된다.
- WSTRB는 write byte lane의 유효성을 표현한다. 부분 write, reserved bit, W1C 등의 의미는 register specification과 함께 적용한다.
- read/write response가 진행 중인 동안 payload와 VALID를 handshake까지 안정적으로 유지해야 한다. unsupported address response도 정의된 계약에 따른다.

## 3. 세 가지 이해 사례

1. AW가 cycle 1에, W가 cycle 3에 handshake되면 둘의 정보를 보관해 올바른 register write를 완료한다.
2. 32-bit register에서 WSTRB=0b0001이면 일반 byte-enable 의미에서는 낮은 byte만 갱신한다. register-specific 예외를 확인한다.
3. BREADY가 0이면 slave는 BVALID와 response를 handshake까지 유지해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

independent AW/W acceptance, WSTRB, register side effect, B/R response, backpressure 및 reset 중 pending 상태를 확인한다.

## 5. 면접에서 설명하기

**질문:** AXI4-Lite는 READY/VALID 제약이 없는 간단한 버스인가?

**답:** 아니다. burst 기능을 단순화했어도 channel handshake와 payload stability의 계약은 중요하다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [14-axi-amba](14-axi-amba.md) · [120-axi-handshake](120-axi-handshake.md) · [125-axi-responses](125-axi-responses.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
