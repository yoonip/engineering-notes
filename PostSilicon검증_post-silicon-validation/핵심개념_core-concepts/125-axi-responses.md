# 125. AXI Response & Timeout — OKAY·SLVERR·DECERR

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AXI response는 target 또는 interconnect가 transaction의 결과를 requester에 전달하는 protocol 정보다. 정상 응답과 slave error, decode error를 구분하며 응답이 오지 않는 timeout은 별도 시스템 수준 판단이다.

## 2. 내부 구조와 동작

```text
Request → Address decode / target processing → B/R response or missing response → Master error handling
```

- 일반 response encoding에는 OKAY, EXOKAY, SLVERR, DECERR가 있으며 EXOKAY는 지원되는 exclusive access 문맥에 관련된다. 각 응답의 의미와 지원 범위를 규격에서 확인한다.
- DECERR는 일반적으로 decode 실패, SLVERR는 target/slave 관련 오류를 나타내지만 interconnect가 생성하는 응답 및 구체적 원인은 설계에 따라 다르다.
- AXI 자체의 backpressure와 시스템이 요구하는 maximum latency, timeout watchdog 및 recovery를 구분한다. write response가 정상이라고 모든 side effect나 payload integrity가 입증되지는 않는다.

## 3. 세 가지 이해 사례

1. unmapped address를 접근하면 interconnect가 DECERR를 반환할 수 있다. 실제 address map이 원인인지 확인한다.
2. 지원하지 않는 접근 폭 또는 target 상태 때문에 SLVERR가 발생할 수 있다.
3. READY가 영원히 낮은 경우 protocol stall만 관측될 수 있어 system timeout 정책을 통해 오류를 검출해야 할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

request ID/address/size, channel handshake, response code, first timeout, target clock/reset, interconnect status 및 recovery를 연결한다.

## 5. 면접에서 설명하기

**질문:** SLVERR가 나오면 무조건 RTL 설계 결함인가?

**답:** 아니다. 불법 접근이나 준비되지 않은 장치에 대한 정상적인 오류 응답일 수도 있다. 사양상 기대 response와 비교한다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [20-watchdog-timeout](20-watchdog-timeout.md) · [121-axi-bursts](121-axi-bursts.md) · [48-error-recovery](48-error-recovery.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
