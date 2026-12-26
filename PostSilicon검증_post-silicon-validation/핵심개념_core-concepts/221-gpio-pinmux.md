# 221. GPIO & Pin Multiplexing — 핀 기능·방향·전기 설정

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

GPIO는 software 또는 hardware가 pin의 digital input/output 상태를 제어하거나 관측하는 interface다. pin multiplexing은 동일 physical pin을 GPIO, UART, SPI 등 여러 peripheral 기능 중 하나에 연결하는 구조다.

## 2. 내부 구조와 동작

```text
Peripheral/GPIO → Pin mux → Pad control → Physical pin → External circuit
```

- pin function, direction, output enable, input enable 및 pad control의 설정은 서로 다르다. pull-up/down, drive strength, slew rate 및 voltage domain은 전기적 동작에 영향을 준다.
- GPIO register의 data output과 실제 pin input sense를 구분한다. external load, open-drain, contention 또는 mux 설정에 따라 두 값이 다를 수 있다.
- reset default와 boot strap, sleep pin state, ownership 및 pinctrl 설정이 상호작용할 수 있다. peripheral clock이 정상이어도 pin mux가 잘못되면 외부 신호가 나오지 않는다.

## 3. 세 가지 이해 사례

1. UART TX register가 동작하지만 pin에서 파형이 없다면 UART clock/reset, pin mux, output enable 및 pad configuration을 분리한다.
2. open-drain line에서 출력 high는 보통 line을 놓는 동작이며 실제 high level은 pull-up과 외부 상태에 의존한다.
3. 부팅 직후에는 신호가 정상이지만 Linux 진입 후 달라지면 bootloader pin setting과 kernel pinctrl의 전환을 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

pin number/function, mux, pad electrical setting, clock/reset, direction, output latch, input sense 및 board schematic의 연결을 비교한다. 실제 pin 전압 변경은 수행하지 않는다.

## 5. 면접에서 설명하기

**질문:** GPIO output register가 1이면 실제 pin 전압도 무조건 high인가?

**답:** 아니다. mux, pad, output enable, external load 및 open-drain 설정 등의 조건에 따라 실제 관측이 다를 수 있다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [07-device-tree](07-device-tree.md) · [31-uart](31-uart.md) · [108-dt-bindings-overlays](108-dt-bindings-overlays.md)

- <https://docs.kernel.org/driver-api/gpio/index.html>
- <https://docs.kernel.org/driver-api/pin-control.html>

[전체 개념 목차](README.md)
