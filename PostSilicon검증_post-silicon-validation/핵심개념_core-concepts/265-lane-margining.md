# 265. PCIe Lane Margining — 수신기 내부 timing/voltage 여유

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe의 지원되는 receiver lane margining은 link가 제공하는 mechanism으로 receiver의 sampling timing 및 지원되는 voltage 방향의 여유를 평가할 수 있게 한다. 표준 기능의 capability, mode 및 단위를 정확히 이해해야 한다.

## 2. 내부 구조와 동작

```text
Operational link → Select supported receiver/lane → Apply defined margining steps → Observe error/status → Compare lane margins
```

- timing margin과 voltage margin은 서로 다른 dimension이다. device가 광고하는 지원 여부와 step/resolution, error reporting semantics를 확인한다.
- 수신기 내부 margining과 oscilloscope eye, transceiver IBERT scan은 관측 위치와 sampling/control method가 다르므로 수치를 직접 동일시하지 않는다.
- retimer 및 여러 receiver가 있는 physical path에서는 어느 receiver를 관측하는지 중요하다. 실제 검사 조건과 영향 범위는 platform 규격 및 승인 절차를 따른다.

## 3. 세 가지 이해 사례

1. lane 0의 timing margin만 작다면 per-lane channel, receiver adaptation, lane mapping 및 configuration 차이를 분석한다.
2. 동일 lane을 다른 link rate에서 비교할 때 UI 기준과 절대 시간 단위를 구분한다.
3. lane margin이 넓어도 장시간 application data integrity 및 traffic workload는 별도 요구사항이다.

## 4. 실무에서 보는 증거와 오류 판단

receiver identity, supported dimensions, step size/units, link speed/width, margin definition, equalization state, error policy 및 measurement conditions를 명시한다.

## 5. 면접에서 설명하기

**질문:** Lane margining 결과를 그대로 외부 scope eye width와 비교해도 되는가?

**답:** 아니다. 관측 위치, reference, threshold, scan method와 units를 확인한 후 의미 있는 비교를 구성해야 한다.

## 6. 관련 개념과 참고 자료

[134-pcie-ltssm](134-pcie-ltssm.md) · [141-pcie-link-equalization](141-pcie-link-equalization.md) · [144-eye-bathtub](144-eye-bathtub.md) · [250-pcie-switch-retimer](250-pcie-switch-retimer.md)

- <https://pcisig.com/specifications>
- <https://pcisig.com/faq>

[전체 개념 목차](README.md)
