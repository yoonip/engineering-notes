# 18. Power & Thermal — 전력·온도·DVFS

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

시스템 전력은 switching에 의한 dynamic power, leakage, 기타 전원·I/O 손실 등으로 구성된다. 소비 전력은 온도와 연결되고, 전압·주파수 조절 및 idle state는 성능과 전력의 절충을 만든다.

## 2. 구조와 흐름

```text
Workload → Activity/frequency/voltage → Power → Thermal response → Throttling / DVFS feedback
```

- CMOS switching power는 단순화하면 α·C·V²·f로 근사한다. leakage는 공정·전압·온도 등에 영향을 받는다. 전체 보드 입력 전력과 SoC 개별 rail 전력은 동일하지 않다.
- DVFS는 동작점(전압·주파수)을 바꾼다. 일반적으로 주파수 증가 전 충분한 전압 확보와 전압 감소 전 주파수 낮춤 등 안전한 sequencing이 필요하며 실제 순서는 플랫폼 규격을 따른다.
- 열은 시간 지연을 가지고 변화한다. thermal throttling은 온도를 보호하기 위해 성능을 줄일 수 있으며 순간 전류 peak, 평균 전력, energy와 steady-state 온도를 구분한다.

## 3. 이해를 돕는 사례

1. 동일 α,C,f 조건에서 전압이 1.0 V에서 0.9 V가 되면 단순 dynamic power 비는 0.81이다. 전체 시스템 전력이 19% 감소한다는 보장은 없다.
2. 10 W로 5초 실행한 작업과 6 W로 10초 실행한 작업의 energy는 각각 50 J와 60 J다. 낮은 전력이 반드시 낮은 에너지는 아니다.
3. 장시간 부하에서 throughput이 감소하면 clock frequency, thermal limit, workload, voltage 및 오류 카운터를 함께 본다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- P=V×I의 측정 위치·sampling rate·센서 오차·온도 안정화 조건을 명확히 한다. TDP와 실시간 측정 전력을 혼용하지 않는다.
- 실제 전압 변경은 지원 범위와 안전 조건이 필요하다. 개념 예시의 전압을 임의 장치에 적용하지 않는다.

## 5. 스스로 설명하기

**질문:** DVFS 검증은 왜 성능 시험인가 동시에 안정성 시험인가?

**답:** 동작점 전환이 latency와 throughput을 바꾸며 잘못된 sequencing이나 margin 부족은 데이터 오류·hang을 유발할 수 있기 때문이다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [17-clock-reset](17-clock-reset.md) · [37-power-integrity](37-power-integrity.md) · [40-shmoo](40-shmoo.md)

- [Linux CPUFreq](https://docs.kernel.org/admin-guide/pm/cpufreq.html)
- [Linux thermal sysfs API](https://docs.kernel.org/driver-api/thermal/sysfs-api.html)

[전체 개념 목차](README.md)
