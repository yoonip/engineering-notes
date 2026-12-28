# Tesla 구동모터 · SiC 인버터 · 전력반도체 — Drive Unit의 전자기·전력·열 설계

**2026-12-28 KST · 공개자료 기반 독립 엔지니어링 리더 설계 검토.** Tesla 직원의 의견, 비공개 설계 문서 또는 제품 적합 판정이 아니다. 회사 공개 사실과 역사적 사양, 독립 자료, 일반 공학 이론, 설명용 가정을 구분한다. [공통 실험 코드](../tesla-deep-systems-lab.js) · [실행 결과 JSON](../tesla-deep-systems-lab-results.json). 126개의 교육용 assertion을 실행하고 GitHub 소스 재조회 후 함수 실행 결과와 비교했다. 실제 Tesla 제품 또는 설비에 연결하거나 측정하지 않았다. 모든 제품 DVP 항목은 NOT RUN이다.

## 1. 실제 제품 사양과 과거 teardown의 범위
Tesla 미국 Model S 매뉴얼은 Model S/Plaid의 liquid-cooled PMSM과 Plaid의 carbon-fiber-wrapped rotor, Plaid 2개 rear motors를 명시한다. Cybertruck 한국·미국 매뉴얼에는 trim별 PMSM 및 induction motor 조합, 15.02:1 fixed drive ratio가 공개되어 있다. 2018년 Model 3 RWD inverter의 SiC MOSFET 적용은 System Plus Consulting teardown을 인용한 전문매체에서 확인했다. 이는 특정 역사적 inverter이며 최신 Model 3/Y/Cybertruck/Semi의 소자·수량·공급사를 확정하지 않는다.

| 공개 사례 | Motor/drive 관련 확인 | 범위 |
| --- | --- | --- |
| Model S Plaid | 수냉식 PMSM, carbon-fiber-wrapped rotor; 후방 2개 | 공식 매뉴얼 해당 구성 |
| Cybertruck AWD | front induction, rear PMSM | 공식 매뉴얼 |
| Cyberbeast | front PMSM, rear 2 induction | 공식 매뉴얼 |
| 2018 Model 3 RWD | SiC 기반 traction inverter의 외부 분석 | teardown 관련 보도, 최신 BOM 아님 |

모터·인버터·감속기·냉각·전력 소자의 공동 최적화는 EV의 peak power, efficiency map, mass, NVH, 내구성, 비용을 결정한다. 특정 motor type 하나만으로 모든 운행 효율을 판단할 수 없다.

## 2. 에너지 경로와 전기-기계 변환
~~~mermaid
flowchart LR
  B[HV battery] --> DC[DC link / power conversion]
  DC --> I[Traction inverter]
  I --> M[3-phase motor]
  M --> G[Fixed-ratio transmission]
  G --> W[Mechanical load]
  T[Thermal system] -.-> I
  T -.-> M
  S[Measurement and approved control] -.-> I
~~~
실제 배선도·회로도·실차 제어 흐름이 아닌 일반 에너지 관계도이다. P_elec=VI 또는 3상 전력, P_mech=Tω. 회생 시 에너지 방향이 달라진다. battery power와 wheel power 사이에는 여러 손실이 존재한다.

## 3. PMSM와 induction motor의 물리
PMSM은 rotor의 자속과 stator의 회전자계가 동기적으로 결합하여 torque를 만든다. induction motor는 stator field와 rotor의 상대 속도(slip)로 rotor 전류를 유도한다. rotor copper loss, magnet material and temperature, speed-dependent iron loss, inverter current 및 field weakening 요구가 다르다.
기계 각속도 ω_m=2π rpm/60. pole pairs p에서 전기 각속도 ω_e=pω_m. 유도기의 rotor slip은 motoring에서 보통 동기 속도보다 rotor가 느린 상태를 표현한다. 실제 Tesla motor pole count, winding layout, magnet flux, maximum operating point는 확인되지 않았다.

## 4. dq 좌표계와 torque의 분해
Clarke/Park transform은 3상 balanced quantity를 stationary αβ 및 rotating dq 좌표로 표현하는 일반 수학이다. 일반 PMSM의 sinusoidal dq 가정과 amplitude-invariant convention에서:
T_e=(3/2)p[ψ_f i_q+(L_d−L_q)i_d i_q].
첫 항 magnet torque, 둘째 reluctance torque. 실제 inductance는 전류와 온도, magnetic saturation에 따라 변할 수 있다.

아래는 p=4, ψ=0.1Wb, Ld=0.3mH, Lq=0.6mH라는 **임의의 교육용 상수**다. 실제 Tesla의 current command, 제어 gain, 안전 limit, motor winding 또는 inverter 설정이 아니다.

| i_d A | i_q A | Magnet torque Nm | Reluctance torque Nm | Total Nm |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 50 | 30.0 | 0.0 | 30.0 |
| 0 | 100 | 60.0 | 0.0 | 60.0 |
| 0 | 150 | 90.0 | 0.0 | 90.0 |
| -50 | 50 | 30.0 | 4.5 | 34.5 |
| -50 | 100 | 60.0 | 9.0 | 69.0 |
| -50 | 150 | 90.0 | 13.5 | 103.5 |
| -100 | 50 | 30.0 | 9.0 | 39.0 |
| -100 | 100 | 60.0 | 18.0 | 78.0 |
| -100 | 150 | 90.0 | 27.0 | 117.0 |

이 결과는 saliency에 따른 torque decomposition 설명이다. 실제 최적 효율이나 MTPA, field weakening, torque capability를 계산하지 않는다. 전압·전류·온도·기계 구조 제약이 누락된 숫자를 실차 운용값으로 사용하면 안 된다.

## 5. SiC MOSFET과 IGBT의 설계 관점
Wide-bandgap SiC는 일반적으로 높은 voltage capability와 switching speed를 활용할 수 있다. Si IGBT, SiC MOSFET, GaN 등은 전압/전류, switching energy, conduction characteristics, temperature, packaging, reliability, cost에 따라 선택한다. 특정 제품의 우열을 generic 물성만으로 결론내리지 않는다.

| Loss source | 일반 모델 | 빠뜨리기 쉬운 조건 |
| --- | --- | --- |
| MOSFET conduction | I_rms² R_on(T) | waveform, temperature, parallel sharing |
| Switching | f_sw(E_on+E_off) | current, voltage, gate condition, parasitics |
| Magnetic | frequency & flux dependent | saturation, hysteresis, eddy currents |
| Capacitor/inductor | ESR, ripple, magnetic loss | operating frequency/temperature |
| Mechanical | bearing, windage, gear loss | speed, lubrication |
| Auxiliary | pump/control power | workload and ambient |

## 6. 실행한 switching loss 민감도
가상의 단일 lumped loss 항에서 event energy 2/5mJ, conduction 50W를 고정하였다. 실제 소자의 switching frequency, waveform 또는 설계 설정이 아니다.
| Illustrative frequency kHz | Event energy mJ | Switching W | Sum W |
| ---: | ---: | ---: | ---: |
| 5 | 2 | 10 | 60 |
| 5 | 5 | 25 | 75 |
| 10 | 2 | 20 | 70 |
| 10 | 5 | 50 | 100 |
| 20 | 2 | 40 | 90 |
| 20 | 5 | 100 | 150 |
| 40 | 2 | 80 | 130 |
| 40 | 5 | 200 | 250 |

~~~mermaid
xychart-beta
  title "Invented switching event loss sensitivity"
  x-axis ["5","10","20","40"]
  y-axis "W" 0 --> 250
  line [60,70,90,130]
  line [75,100,150,250]
~~~
두 선은 2 및 5mJ 가정에 conduction 50W를 합한 단순 모델이다. 높은 switching frequency는 일부 filter/torque ripple 특성을 개선할 수 있으나 switching loss와 EMI 부담을 늘릴 수 있다. 고전압 inverter 실제 제작 및 조작은 자격과 승인 설비가 필요한 별도 영역이다.

## 7. 실제 실행: shaft output과 입력 energy balance
가상의 motor efficiency 94%, inverter efficiency 97%를 모든 operating points에서 고정. 실제 효율 map은 아니다.

| rpm | Torque Nm | Shaft kW | DC input kW | Loss kW |
| ---: | ---: | ---: | ---: | ---: |
| 1000 | 100 | 10.47 | 11.48 | 1.01 |
| 1000 | 200 | 20.94 | 22.97 | 2.03 |
| 3000 | 100 | 31.42 | 34.45 | 3.04 |
| 3000 | 200 | 62.83 | 68.91 | 6.08 |
| 6000 | 100 | 62.83 | 68.91 | 6.08 |
| 6000 | 200 | 125.66 | 137.82 | 12.16 |
| 12000 | 100 | 125.66 | 137.82 | 12.16 |
| 12000 | 200 | 251.33 | 275.64 | 24.31 |

예시의 고속·고토크 조합이 실제 모터의 achievable envelope라고 해석하지 않는다. 정토크/정출력 영역, voltage and mechanical limits, thermal derating, battery power가 함께 제한한다.

## 8. Plaid의 carbon-fiber-wrapped rotor를 이해하는 방법
회전 rotor의 기계 stress는 mass distribution과 속도에 민감하다. 단순 회전 ring의 hoop stress는 ρr²ω²에 비례하는 형태를 갖는다. 실제 복합재 sleeve/rotor는 interference fit, 방향성 stiffness, fatigue, thermal expansion, magnet retention, critical speed, balancing, rotor dynamics를 고려한다. Tesla의 정확한 winding process, material grade, preload 또는 mechanical safety margin을 공개 자료로 역산하지 않는다.
일반적으로 composite sleeve는 고속 rotor 구조의 mass/stiffness 설계를 돕지만 eddy-current heating, thermal conduction, production yield와 cost까지 검증해야 한다.

## 9. Post-Silicon / power electronics validation
전력반도체, driver/controller, isolated sensing, current measurement, DC-link, motor, mechanical load를 동일 시험 시스템의 경계로 정의한다. 실제 bench에서는 제조사가 승인한 dynamometer, power analyzer, 온도 계측, EMC 시험 시설이 필요하다. golden input/measurement uncertainty, vehicle/drive unit variant와 firmware, timebase, operating-point bin을 보존한다.

| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| DRV-01 | Motor identity and configuration | model/revision-specific manifest | NOT RUN |
| DRV-02 | Torque-speed characterization | approved dyno and calibrated reference | NOT RUN |
| DRV-03 | Electrical-to-mechanical efficiency | independent metering boundaries | NOT RUN |
| DRV-04 | Power semiconductor characterization | qualified supplier and bench results | NOT RUN |
| DRV-05 | Thermal behavior | measured device/drive temperatures and losses | NOT RUN |
| DRV-06 | Rotor mechanical integrity | approved material, fatigue and structural qualification | NOT RUN |
| DRV-07 | Sensing and control numerics | validated reference and timing evidence | NOT RUN |
| DRV-08 | EMC | independent applicable qualification report | NOT RUN |
| DRV-09 | Environmental and endurance | authorized lifecycle evidence | NOT RUN |
| DRV-10 | System regression | versioned hardware/software and vehicle evaluation | NOT RUN |

## 10. 출처
- [Tesla Model S subsystems, US](https://www.tesla.com/ownersmanual/models/en_us/GUID-E414862C-CFA1-4A0B-9548-BE21C32CAA58.html), 공식 motor/rotor/gear 설명.
- [Tesla Cybertruck 하부시스템, 한국](https://www.tesla.com/ownersmanual/cybertruck/ko_kr/GUID-32CD64C8-5661-45A8-BFB6-35603858F7FB.html).
- [Electronic Design, 2018 automotive power semiconductor market](https://www.electronicdesign.com/markets/automotive/article/21199578/automotive-power-semiconductor-market-hits-the-throttle), System Plus Consulting의 Model 3 SiC 분석을 인용.
- [기존 Tesla 차량 전장과 Semi](테슬라차량전장과세미충전_tesla-vehicle-systems2026.md).

**판정:** 공개 자료는 역사적 power semiconductor 적용 및 일부 제품의 motor 구성을 뒷받침한다. 실제 efficiency map, control algorithms, power-module rating, rotor lifetime의 독립 제품 검증은 하지 않았다.
