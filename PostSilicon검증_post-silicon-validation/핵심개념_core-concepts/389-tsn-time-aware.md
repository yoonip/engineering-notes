# 389. TSN — 시간 민감 Ethernet과 지연 요구

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Time-Sensitive Networking(TSN)은 IEEE 802.1 계열의 기능들을 통해 Ethernet network에서 timing synchronization, traffic scheduling 및 reliability 관련 요구를 지원하는 접근이다. 하나의 protocol이나 모든 switch에서 자동 활성화되는 기능은 아니다.

## 2. 내부 구조와 동작

```text
Synchronized clocks → Classify traffic → Schedule/shape queues → Transmit over network → Measure deadline/latency
```

- time-aware scheduling은 지원 switch/port의 시간 기반 gate schedule 등을 사용할 수 있다. traffic class, cycle/base time 및 clock synchronization이 일치해야 한다.
- credit-based shaping, frame preemption, policing, redundancy 등의 기능은 서로 다른 목적과 지원 조건을 가진다. end-to-end latency는 전체 path의 configuration에 의존한다.
- PTP 계열의 time synchronization과 packet delivery guarantee를 구분한다. 단순 평균 latency나 best-effort throughput만으로 deadline을 평가하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 control traffic의 deadline이 1 ms라면 average 100 µs라도 일부 packet이 2 ms에 도착하는 상황은 별도 위반이 될 수 있다.
2. 두 switch의 schedule이 동기화되지 않으면 downstream gate를 놓쳐 대기 시간이 늘 수 있다.
3. background traffic을 추가했을 때 high-priority traffic이 요구 latency를 유지하는지와 다른 class의 starvation 여부를 구분한다.

## 4. 실무에서 보는 증거와 오류 판단

timebase/offset, traffic classes, schedule/shaper config, topology, offered load, one-way latency distribution, deadline misses 및 lost/duplicate packets를 기록한다.

## 5. 면접에서 설명하기

**질문:** TSN 지원 Ethernet controller를 쓰면 모든 network latency가 보장되는가?

**답:** 아니다. 전체 path와 기능 구성, synchronization 및 traffic 요구에 대한 검증이 필요하다.

## 6. 관련 개념과 참고 자료

[52-ethernet](52-ethernet.md) · [127-noc-qos](127-noc-qos.md) · [227-network-measurement](227-network-measurement.md) · [292-ptp-time-sync](292-ptp-time-sync.md)

- <https://1.ieee802.org/tsn/>
- <https://docs.kernel.org/networking/index.html>

[전체 개념 목차](README.md)
