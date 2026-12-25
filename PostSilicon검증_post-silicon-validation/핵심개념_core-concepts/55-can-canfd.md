# 55. CAN & CAN FD — 차량·산업 통신

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

CAN은 여러 node가 공유 bus에서 message를 전송하는 통신 규격 계열이다. identifier 기반 arbitration과 오류 검출·상태 관리가 중요하며 CAN FD는 지원 환경에서 payload 크기 및 data phase 전송률을 확장한다.

## 2. 구조와 흐름

```text
Controller → CAN transceiver → Shared differential bus → Receiver | Arbitration / CRC / ACK / error handling
```

- 일반 CAN arbitration에서는 dominant/recessive bit의 bus 특성을 이용해 여러 송신자가 충돌 없이 우선순위를 결정할 수 있다. 일반적인 data frame 경쟁에서 낮은 numerical identifier가 높은 우선순위를 갖지만 frame 형식에 따른 규칙도 있다.
- Classical CAN data frame은 최대 8 byte payload, CAN FD는 최대 64 byte payload를 지원한다. CAN FD는 BRS 설정 및 지원 조건에 따라 data phase를 더 빠르게 전송할 수 있다.
- error counter, error-active/error-passive, bus-off 상태는 오류의 영향 제한과 관련된다. ACK는 다른 node의 수신 참여와 관계되지만 응용 계층 처리가 성공했다는 확인은 아니다.

## 3. 이해를 돕는 사례

1. 동일 format의 CAN data frame identifier 0x100과 0x200이 동시에 arbitration을 시작하면 일반적으로 0x100이 우선한다.
2. CAN frame이 ACK되었어도 수신 application이 해당 message를 처리하지 않았을 수 있다.
3. termination 또는 bit timing이 잘못된 상황에서는 protocol error가 늘 수 있으며 driver queue overflow와 물리 bus error를 구분해야 한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- nominal/data bit timing, frame format, identifier, error counter, bus-off 및 payload sequence를 관측한다.
- 실제 차량이나 운행 중인 안전 관련 네트워크에 시험 message를 주입하지 않는다. 이 문서는 개념 사례만 제공한다.

## 5. 스스로 설명하기

**질문:** CAN FD는 모든 기존 CAN node와 항상 호환되는가?

**답:** 아니다. controller의 FD 지원·tolerance, bus 구성 및 frame 설정에 따라 달라지며 classical CAN만 지원하는 node는 FD frame을 오류로 처리할 수 있다.

## 6. 관련 개념과 참고 자료

[11-interrupt](11-interrupt.md) · [33-i2c](33-i2c.md) · [38-signal-integrity](38-signal-integrity.md) · [48-error-recovery](48-error-recovery.md)

- [CAN in Automation](https://www.can-cia.org/)
- [Linux SocketCAN](https://docs.kernel.org/networking/can.html)

[전체 개념 목차](README.md)
