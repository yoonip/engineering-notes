# 40. Shmoo Plot — 동작 마진 지도

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

두 개 이상의 시험 조건을 바꾸며 기능 또는 성능 판정 결과를 기록해 동작 영역과 실패 경계를 시각화하는 characterization 방법이다. 흔한 축은 전압과 주파수, sampling phase와 threshold 등이다.

## 2. 구조와 흐름

```text
Condition grid → Test per point → PASS/FAIL/UNKNOWN → Boundary / Margin / Repeatability
```

- 각 point는 지정 조건, workload, duration, sample 및 판정 기준과 함께 해석한다. 미시험이나 장비 오류는 기능 FAIL과 별도 상태로 남긴다.
- PVT와 sweep 방향, thermal settling, hysteresis, measurement uncertainty가 경계에 영향을 줄 수 있다. 같은 좌표라도 반복 결과가 다를 수 있다.
- margin은 nominal point에서 실패 경계까지의 거리나 허용 범위로 정의할 수 있다. 단위와 축, interpolation 가정을 명시하며 sparse grid만으로 정확한 경계를 단정하지 않는다.

## 3. 이해를 돕는 사례

1. 가상의 voltage-frequency grid에서 0.95 V/800 MHz가 PASS, 0.90 V/800 MHz가 FAIL이면 두 점 사이의 경계 위치는 추가 측정 없이는 알 수 없다.
2. 동일 좌표에서 10회 중 2회 실패했다면 단순 PASS 한 칸보다 intermittent 상태와 반복 수를 표시하는 것이 적절하다.
3. sampling phase-threshold eye scan의 PASS 영역과 voltage-frequency shmoo는 둘 다 지도 형태이지만 물리적 축과 판정 의미가 다르다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 축, 단위, step, nominal point, temperature, sample ID, repeat count, criteria, UNKNOWN 및 측정 시간의 기록이 핵심이다.
- 안전한 실제 동작 범위를 넘는 sweep을 이 개념 문서의 예시로 수행하지 않는다.

## 5. 스스로 설명하기

**질문:** Shmoo에서 PASS 면적이 넓으면 제품이 무조건 더 좋은가?

**답:** 아니다. 동일한 조건·판정·축·표본과 요구 범위에서 비교해야 하며 기능 마진과 성능·전력 목표의 관계도 고려해야 한다.

## 6. 관련 개념과 참고 자료

[16-serdes](16-serdes.md) · [18-power-thermal](18-power-thermal.md) · [41-pvt](41-pvt.md) · [42-characterization](42-characterization.md)

- [AMD transceiver documentation](https://docs.amd.com/)
- [NIST Engineering Statistics Handbook](https://www.itl.nist.gov/div898/handbook/)

[전체 개념 목차](README.md)
