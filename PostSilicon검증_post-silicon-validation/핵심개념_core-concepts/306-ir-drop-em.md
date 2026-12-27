# 306. IR Drop & Electromigration — 전원망의 정적·동적 제약

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

IR drop은 resistive power network에서 전류가 흐를 때 supply voltage가 저하되는 현상이다. electromigration(EM)은 current density와 온도 등의 영향으로 interconnect material이 이동하며 장기 degradation을 일으킬 수 있는 mechanism이다.

## 2. 내부 구조와 동작

```text
Power source → On-chip power grid / vias → Local cell current → Voltage drop / current-density stress
```

- static IR analysis는 대표적인 평균 또는 정적 load 조건을, dynamic voltage-drop analysis는 시간에 따른 switching/current transient를 고려할 수 있다. package/board와 on-die PDN을 구분한다.
- local voltage drop은 circuit delay와 timing margin에 영향을 줄 수 있다. voltage가 regulator 출력에서 정상이어도 die 내부 위치에 따라 공급 조건이 다를 수 있다.
- EM analysis에는 conductor geometry, current density, temperature, duty 및 technology reliability model이 필요하다. 간단한 resistance 계산이 lifetime sign-off를 대신하지 않는다.

## 3. 세 가지 이해 사례

1. 가상 power path 5 mΩ에서 4 A가 흐르면 단순 DC drop은 20 mV다. local transient와 spatial variation은 별도다.
2. 동시 switching activity가 큰 workload에서만 timing-related failure가 발생하면 dynamic droop과 functional concurrency를 분리한다.
3. 같은 total current라도 좁은 local interconnect에 전류가 집중되면 current density가 높을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

power-grid/model revision, load assumptions, rail/source/reference, spatial voltage, peak/average current density, temperature, timing impact 및 lifetime criteria를 기록한다.

## 5. 면접에서 설명하기

**질문:** IR drop과 EM은 둘 다 전원 관련이므로 동일 시험인가?

**답:** 아니다. IR drop은 전압 강하와 즉각적 동작 조건, EM은 장기 material degradation과 관련된 별도 현상이다.

## 6. 관련 개념과 참고 자료

[37-power-integrity](37-power-integrity.md) · [167-aging-mechanisms](167-aging-mechanisms.md) · [263-pdn-transient](263-pdn-transient.md) · [304-physical-design-flow](304-physical-design-flow.md)

- <https://openroad.readthedocs.io/>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
