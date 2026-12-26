# 219. Register Access Patterns — W1C·W1S·RMW·reserved bit

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

register access는 단순히 값을 읽고 쓰는 작업이 아니라 bit별 access type, side effect, reset value, ordering 및 ownership을 만족하는 작업이다. 일반 RAM처럼 처리하면 상태 정보가 사라지거나 unintended write가 발생할 수 있다.

## 2. 내부 구조와 동작

```text
Read register contract → Select access width/mask → Apply RW/W1C/W1S rule → Verify defined effect
```

- RW field는 일반 RMW가 가능한 경우에만 기존 값을 읽고 원하는 bit를 변경한다. hardware나 다른 CPU가 동시에 갱신하는 field에서는 별도 synchronization이나 set/clear alias가 필요할 수 있다.
- W1C는 1을 쓴 bit의 상태를 지우는 의미, W1S는 1을 쓴 bit를 설정하는 의미다. mixed semantics와 reserved bit의 쓰기 요구는 TRM을 확인한다.
- read-to-clear, write-only, self-clearing command 및 posted write는 ordinary readback semantics와 다르다. 검증 read 자체가 상태를 바꿀 수 있다.

## 3. 세 가지 이해 사례

1. W1C status=0xB에서 bit1만 clear하려면 write value 0x2를 사용한다는 일반 모델이다. status 전체를 read-modify-write하면 다른 pending bit도 지울 수 있다.
2. command register의 start bit가 self-clear되면 readback 0은 start 실패가 아니라 정상 진행일 수 있다.
3. reserved bit는 reset value를 그대로 쓸지 zero를 쓸지 또는 preserve할지 register 규격에 따라 다르다.

## 4. 실무에서 보는 증거와 오류 판단

TRM register table, access width, mask, mixed access semantics, reserved-bit rule, concurrency, read/write side effects 및 actual transaction을 확인한다.

## 5. 면접에서 설명하기

**질문:** 모든 register에 write한 값을 그대로 readback하면 검증할 수 있는가?

**답:** 아니다. W1C, self-clearing, write-only 및 read side effect가 있는 register는 사양에 맞는 expected effect를 검증해야 한다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [11-interrupt](11-interrupt.md) · [123-axi-lite](123-axi-lite.md) · [202-c-bit-operations](202-c-bit-operations.md)

- <https://docs.kernel.org/driver-api/device-io.html>
- <https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM>

[전체 개념 목차](README.md)
