# Intel 기술 리뷰 V-D — Xeon rack 전력·냉각·열 설계·에너지 검증

2026-12-28. Intel 공식 compute 제품 및 partner ecosystem 자료에 기초한 독립 시스템 엔지니어링 리뷰. 실제 Intel rack, CDU, 전원 설비 또는 냉각 시스템의 시험/설계 승인을 수행하지 않았다. 계산 예시는 개념 설명이며 전기·냉각 설비의 실제 규격 선정에 사용할 수 없다.

## 1. 공개된 rack 규모와 역할 구분

Intel의 Computex 2026 발표 [R1]는 Xeon 6+ liquid-cooled rack 예제로 32U compute space, 36,864 cores 및 약 100kW compute rack power를 제시한다. [R2]는 384TB DDR5, 소켓당 768GB/s memory BW를 포함한 예제를 제시한다. OEM rack 설계의 정확한 topology, 냉각수 온도/유량, 전원 분기 정격 및 실측 전력 분포는 별도 확인이 필요하다.

| 수치 | 의미 |
|---|---|
| 36,864 cores | 발표상 rack compute density |
| 약 100kW | 발표상 rack power, 측정 scope 확인 필요 |
| 32U | compute space, 전체 rack height 아님 |
| 384TB | 발표상 전체 rack memory capacity |

Intel은 compute layer와 cooling ecosystem 검증에 관여하지만 직접 모든 facility infrastructure를 제공하지는 않는다고 설명한다 [R3,R4]. CPU vendor의 발표를 site electrical/thermal certification으로 해석하지 않는다.

## 2. 전력과 에너지의 계층

```mermaid
flowchart TD
  G[Facility electrical supply] --> P[Power distribution / conversion]
  P --> R[Rack power]
  R --> C[Server PSU / VRM]
  C --> S[CPU / GPU / DRAM / NIC]
  S --> H[Heat]
  H --> K[Cooling subsystem]
  K --> F[Facility heat rejection]
```

CPU TDP, package power, server wall power, rack IT power, facility power, energy consumption(kWh)을 구분한다. TDP는 vendor가 정의한 thermal design parameter이지 순간 maximum current 또는 실제 energy가 아니다.

MODEL: 100kW 일정 IT load × 24h = 2,400kWh/day. PUE 1.2 가정 시 facility energy = 2,880kWh/day; PUE 1.4라면 3,360kWh/day. 차이 480kWh/day. 365일 같은 조건이면 175,200kWh/year. 실제 site PUE는 시간, 외기, load, cooling mode에 따라 변한다. 다른 site/period의 PUE만으로 hardware 효율을 평가하지 않는다.

PUE=total facility energy / IT equipment energy. 동일 시간 및 계측 경계가 필요하다. PUE가 낮더라도 total IT demand가 커지면 전체 energy는 증가할 수 있다.

## 3. Heat transfer 및 cooling architecture

```mermaid
flowchart LR
  D[Die / hotspot] --> T[TIM and heat spreader]
  T --> C[Cold plate or heatsink]
  C --> L[Coolant / airflow]
  L --> E[Heat exchanger]
  E --> A[Facility heat rejection]
```

| 방식 | 열 제거 경로 | 검증 고려 |
|---|---|---|
| air cooling | heatsink → air → room/exhaust | airflow, fan curve, recirculation |
| cold plate | chip → plate → coolant | flow, pressure, contact, leak detection |
| immersion | equipment → dielectric fluid | material compatibility, maintenance, fluid behavior |
| hybrid | liquid on hotspot + air for other components | uncovered components and shared paths |

Intel sustainability page [R4]의 PUE/efficiency 관련 수치는 회사 사례 및 조건에 따른 주장이다. 모든 site에서 재현된다고 가정하지 않는다.

### 3.1 단순 thermal resistance

MODEL: junction-to-coolant effective Rθ=0.08K/W, power=350W, coolant=40°C 가정 → steady ΔT=28K, junction estimate 68°C. power 500W면 ΔT=40K, junction 80°C. 실제 thermal path는 spatial, nonlinear, time-varying이며 TIM, cold plate, flow, leakage, neighboring components 영향이 있다. 이 값은 Xeon이나 D270의 온도 제한 또는 권장 coolant 설정이 아니다.

Transient lumped RC model: T(t)=Tamb+P Rθ(1−exp(−t/τ)), τ=RθCθ. 가정 τ=60s, P=350W, Rθ=0.08K/W → 60s 후 상승 17.7K, 180s 후 26.6K. short benchmark와 steady-state test의 차이를 설명하는 예제. 실제 silicon hotspot 응답은 여러 thermal time constant를 갖는다.

### 3.2 Coolant heat balance

이상적 열수지 Qdot=mdot cp ΔT. 100kW 중 80kW가 액체로 전달된다고 가정하고 물의 cp≈4180J/(kg·K), ΔT=10K라면 mdot≈1.914kg/s. 밀도 1kg/L 가정 시 약 114.8L/min. 실제 coolant mixture, allowable pressure, pump curves, flow distribution, residual air load, transients는 별도다.

이 계산은 rack plumbing, pump 또는 pressure rating의 설계값이 아니다. 실제 시설은 전문 엔지니어의 승인된 설계, manufacturer specifications, safety interlocks, 누수 대응 및 현장 규격을 따른다.

## 4. 전력 무결성과 rack transients

CPU/GPU workload가 동시에 바뀌면 평균 전력보다 짧은 load transient가 중요해질 수 있다. PSU/VRM transient response와 cable/busbar의 전기적 제한을 구분한다. 기존 18A-P 리뷰의 I×R 및 L×dI/dt 근사는 chip/package PDN 이해용이며 facility 전원 설계와 별개다.

| 측정 층 | 지표 |
|---|---|
| rail | calibrated voltage/current transient |
| package | frequency, temperature, reported power |
| server | input energy, PSU state, cooling |
| rack | total input, peak, synchronized workload |
| facility | energy, cooling overhead, PUE |

time synchronization이 필요하다. 1초 평균 power log는 더 짧은 transient를 포착하지 못할 수 있다. sampling bandwidth, sensor uncertainty 및 scope를 기록한다. 고전압·대전류 계측은 승인된 계측 장비 및 전문 인력이 수행한다.

## 5. Performance-per-watt와 서비스 밀도

MODEL: rack A 100kW, 20,000 SLO-qualified requests/s →0.2 requests/J, rack B 80kW, 18,000 requests/s→0.225 requests/J. B가 energy efficiency는 좋지만 capacity는 낮다. total cost 및 deployment footprint, redundancy, queueing을 함께 비교한다. 요청의 난도, token 수, accuracy, SLA가 다르면 requests/J 단독 비교는 의미가 없다.

thermal throttling으로 순간 peak가 높은 rack이 긴 실행에서 낮은 goodput을 제공할 수도 있다. steady-state workload와 arrival-rate ramp, p99, dropped requests, energy를 함께 기록한다. cooling PUE가 개선되어도 computational correctness가 저하되면 release를 보류한다.

## 6. 시스템 qualification (15개 제안)

| ID | 대상 | evidence |
|---|---|---|
| R01 | rack configuration | serial/BOM/power and cooling scope |
| R02 | sensor calibration | error bounds and location |
| R03 | idle power | wall and package domains |
| R04 | load ramp | sustainable power/throughput |
| R05 | simultaneous workloads | transient traces within rated limits |
| R06 | steady-state thermal | hotspot and throttling |
| R07 | cooling telemetry | approved flow/temp/pressure readings |
| R08 | uncovered components | DIMM/NIC/storage temperatures |
| R09 | transient response | approved workload step and telemetry |
| R10 | workload integrity | known-answer output |
| R11 | service latency | p50/p95/p99, goodput |
| R12 | authorized failure simulation | modeled containment and alert |
| R13 | maintenance/recovery readiness | approved procedures and logs |
| R14 | facility energy comparison | consistent scope and time |
| R15 | long-duration operation | reliability and energy evidence |

실제 cooling fault를 임의로 만들거나 보호 기능을 변경하지 않는다. safety scenario는 제조사 승인 절차, simulation/HIL 또는 전문 facility test를 사용한다. 이 표는 제안일 뿐 실행 기록이 아니다.

## 7. 결론

데이터센터 설계에서 코어 밀도와 accelerator throughput은 전력 공급, 열 제거, 메모리/네트워크, software goodput이 함께 성립해야 가치가 있다. 100kW rack의 headline 숫자를 CPU TDP 합으로 대체하지 않고 physical constraints 및 service-level evidence를 분리한다.

## 출처
- [R1 Intel Computex 2026](https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/intel-announces-new-ai-innovations-at-computex.html)
- [R2 Intel Xeon 6+](https://www.intel.com/content/www/us/en/products/details/processors/xeon/6-plus-series.html)
- [R3 Intel data center overview](https://www.intel.com/content/www/us/en/data-center/topics/data-center-basics.html)
- [R4 Intel data center sustainability](https://www.intel.com/content/www/us/en/data-center/sustainability.html)
