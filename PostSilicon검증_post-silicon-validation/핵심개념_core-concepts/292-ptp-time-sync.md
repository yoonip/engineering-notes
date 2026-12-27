# 292. PTP & Hardware Timestamping — 네트워크 시간 동기화

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Precision Time Protocol(PTP)은 네트워크상의 clock을 서로 동기화하는 데 활용되는 표준 protocol 계열이다. hardware timestamping 및 PTP Hardware Clock(PHC)은 packet event의 시간 관측 정확도를 높이는 데 도움이 될 수 있다.

## 2. 내부 구조와 동작

```text
Grandmaster/reference → PTP message exchange → Estimate offset/delay → Adjust/discipline local clock → Timestamp application
```

- PTP profile과 clock role, sync/delay exchange, one-step/two-step 등은 규격과 configuration에 따른다. network delay asymmetry는 offset 추정 오차를 만들 수 있다.
- hardware timestamp는 MAC/PHY/controller 등 지정된 관측 위치에 근접한 시점에서 기록될 수 있다. software timestamp와 측정 지점이 다르다.
- PHC, OS system time, monotonic time 및 application timestamp는 독립 clock일 수 있다. synchronization 상태와 clock adjustment 중의 동작을 검토한다.

## 3. 세 가지 이해 사례

1. 두 장치의 clock이 동기화되지 않았다면 sender timestamp와 receiver timestamp의 차이를 정확한 one-way latency로 해석하기 어렵다.
2. 경로가 비대칭이면 round-trip delay를 반으로 나누어 얻은 가정이 offset 추정에 영향을 줄 수 있다.
3. software timestamp의 scheduling jitter가 큰 경우 hardware timestamping은 해당 관측 지연을 줄이는 데 도움이 될 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

PTP profile/domain, clock roles, timestamp location, PHC/system clock relation, offset/delay statistics, asymmetry 및 synchronization quality를 기록한다.

## 5. 면접에서 설명하기

**질문:** PTP를 켜면 모든 장치의 timestamp 오차가 0이 되는가?

**답:** 아니다. network path, oscillator, timestamp implementation 및 synchronization algorithm의 한계가 있다.

## 6. 관련 개념과 참고 자료

[86-timers-timebase](86-timers-timebase.md) · [227-network-measurement](227-network-measurement.md) · [291-clock-domain-timestamps](291-clock-domain-timestamps.md) · [52-ethernet](52-ethernet.md)

- <https://docs.kernel.org/driver-api/ptp.html>
- <https://docs.kernel.org/networking/timestamping.html>

[전체 개념 목차](README.md)
