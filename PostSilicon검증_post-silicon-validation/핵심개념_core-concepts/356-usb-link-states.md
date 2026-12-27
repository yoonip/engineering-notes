# 356. USB SuperSpeed Link States — training·절전·복귀

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

USB SuperSpeed 계열의 link는 generation과 mode에 따른 physical/link training 및 operational/low-power state를 사용한다. 일반적인 USB 2.0 전송과 동일한 상태 머신이 아니며 host controller의 device lifecycle과 구분해야 한다.

## 2. 내부 구조와 동작

```text
Physical attach → Link detection/training → Operational U0 (applicable mode) → Low-power/recovery states → Data transfers
```

- 지원 SuperSpeed link의 LTSSM에는 Detect/Polling/Recovery 및 U0/U1/U2/U3 계열 상태 등이 정의될 수 있다. 세대별 state와 전이 조건은 규격을 확인한다.
- U1/U2/U3 등의 state는 power와 exit latency 및 suspend behavior가 다르다. device runtime PM과 실제 link state를 구분한다.
- link error/recovery, endpoint halt 및 xHCI completion error는 서로 다른 계층의 증상이다. logical USB enumeration과 physical training을 분리한다.

## 3. 세 가지 이해 사례

1. USB device가 예상보다 낮은 speed로 열거되면 cable/port capability와 SuperSpeed training 결과를 먼저 구분한다.
2. idle 후 첫 transfer의 latency만 늘면 low-power state exit와 OS scheduling을 비교한다.
3. endpoint stall이 발생했어도 SuperSpeed physical link가 operational U0 상태를 유지할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

USB generation/mode, negotiated speed, link states, port/controller status, suspend/resume, endpoint error, cable and device capability를 연결한다.

## 5. 면접에서 설명하기

**질문:** USB link가 정상으로 올라오면 모든 endpoint 전송이 정상인가?

**답:** 아니다. physical/link 상태와 endpoint/transfer, driver 및 application data를 별도 검증해야 한다.

## 6. 관련 개념과 참고 자료

[53-usb](53-usb.md) · [16-serdes](16-serdes.md) · [107-runtime-pm](107-runtime-pm.md) · [228-usb-xhci](228-usb-xhci.md)

- <https://www.usb.org/documents>
- <https://docs.kernel.org/driver-api/usb/index.html>

[전체 개념 목차](README.md)
