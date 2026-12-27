# 390. CAN Error Confinement — TEC·REC·Error Passive·Bus-Off

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

CAN controller는 protocol error를 감지하고 transmit/receive error counter 등을 이용해 자신의 error state를 관리할 수 있다. error-active, error-passive 및 bus-off는 서로 다른 fault confinement 상태이며 정확한 규칙은 CAN 규격을 따른다.

## 2. 내부 구조와 동작

```text
Frame transmission/reception → Detect protocol error → Update error counters → Error state transition → Defined recovery
```

- bit/stuff/CRC/form/ACK error 등은 원인과 관측 위치가 다르다. error frame 및 controller reporting의 의미를 구분한다.
- TEC/REC는 error condition에 따라 규격상 서로 다른 규칙으로 갱신된다. 단순히 모든 frame error가 양쪽 counter에 1씩 더해진다고 가정하지 않는다.
- bus-off는 error confinement를 위해 controller의 bus 참여가 제한되는 상태다. 자동/수동 recovery 설정과 OS driver 정책, 실제 system safety 요구를 확인한다.

## 3. 세 가지 이해 사례

1. ACK가 관측되지 않는 경우 다른 node의 참여, frame timing 및 electrical path를 먼저 구분한다.
2. 특정 mode에서만 error counter가 증가하면 bit timing, transceiver, termination 및 frame compatibility를 검토한다.
3. bus-off 이후 controller가 다시 online되어도 누락된 application message와 state synchronization은 별도 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

bit timing/mode, error class, TEC/REC and controller state, frame sequence, transceiver/physical condition, recovery policy 및 application integrity를 분석한다. 차량이나 운영 bus에 메시지를 주입하지 않는다.

## 5. 면접에서 설명하기

**질문:** bus-off는 곧 CAN controller 칩이 물리적으로 파손되었다는 뜻인가?

**답:** 아니다. 규정된 error confinement 상태이며 원인은 bus, configuration, 다른 node 또는 controller 등 다양할 수 있다.

## 6. 관련 개념과 참고 자료

[55-can-canfd](55-can-canfd.md) · [65-ras](65-ras.md) · [48-error-recovery](48-error-recovery.md) · [340-end-to-end-protection](340-end-to-end-protection.md)

- <https://docs.kernel.org/networking/can.html>
- <https://www.can-cia.org/>

[전체 개념 목차](README.md)
