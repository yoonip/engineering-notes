# Tesla Megapack 3 · Megablock · Powerwall · Autobidder — 전력망·저장·운영

**기준일 2026-12-28 KST.** 공개 자료를 바탕으로 한 독립 엔지니어링 리더의 설계 검토. 실제 Tesla 내부 문서·장비 시험·제품 적합 판정이 아니다. 공개 사양, 회사 전망, 독립 보도, 설명용 모델을 구분한다. 관련 [실행 코드](../tesla-systems-engineering-lab.js)와 [실제 실행 결과](../tesla-systems-engineering-lab-results.json)는 공통 실험에 통합했다. 모든 실제 Tesla product test는 NOT RUN이다.

## 1. 제품과 실제 상태
| 제품 | 공개 수치/기능 | 주의 |
| --- | --- | --- |
| Megablock | 공식 페이지 9.4MWh, 4.7MW, 최대 91% round-trip efficiency | 특정 구성/조건, 2~8 Megapack 3 통합 범위와 별도 |
| Megapack 주문 페이지 | 2h 구성 1,927kW / 3,854kWh; 4h 구성 979kW / 3,916kWh | 별도 주문 페이지의 사양, Megapack 3 단위 사양으로 전용하지 않음 |
| Powerwall 3 | 북미 공식 13.5kWh AC usable, 11.5kW continuous까지 | 설치·구성·국가에 따라 출력 다름 |
| Autobidder | 시장 예측·dispatch 일정·입찰·telemetry 기반 운영 | 알고리즘 및 수익률 비공개 |
| Texas Megafactory | Q3 production 시작, 계획/설치 50GWh | 실제 생산/출하량과 구별 |
| Energy deployed | 2026년 3분기까지 36.0GWh (10-Q) | 설치 능력과 다름 |

## 2. BESS(Battery Energy Storage System)의 구성
~~~mermaid
flowchart LR
  B[Battery cells / racks] <--> PCS[Power conversion system]
  PCS <--> M[Medium-voltage integration]
  M <--> G[Grid or site load]
  B --> S[BMS and health monitoring]
  S --> E[Energy management system]
  E --> PCS
  F[Forecast / market signals] --> E
  P[Protection and safety boundary] -.-> M
~~~
개념도이며 Tesla internal wiring·controls·protection settings이 아니다. BMS는 셀 상태·제약, PCS는 전력 변환, EMS는 시간·수요·에너지 운영, 계통 연계는 보호·전압/주파수·규정 적합성을 담당하는 일반적 분리이다.

## 3. Energy vs Power
MWh는 저장량, MW는 순간 전력. 9.4MWh / 4.7MW = 2h. 이는 nominal ratio로서 실제 usable energy, power derating, reserve, efficiency, aging을 따로 본다. 91% round-trip efficiency라면 10MWh 충전 입력에서 같은 정의의 왕복 출력이 최대 사양 가정상 9.1MWh이다. 9.4MWh에서 91%를 한 번 더 적용하는 것이 항상 맞는 것은 아니다(제품 AC/DC 경계 정의 확인).

Powerwall 3의 공식 13.5kWh usable AC를 단순 적용하면 1kW 부하 13.5h, 3kW 4.5h, 11.5kW 약 1.17h이다. 실제 가정의 load variation, reserve, temperature, conversion/auxiliary losses, 제품 구성은 고려하지 않았다. 설치·계통 연계는 자격 있는 전문가의 승인된 절차를 따른다.

## 4. Grid following vs grid forming
Grid-following inverter는 계통의 voltage/phase를 기준으로 전류를 제어하는 일반적인 구조이고, grid-forming은 자체 전압/주파수 기준과 동특성을 제공할 수 있는 방향이다. GFM이 무한한 전력이나 islanded operation의 보편적 허가를 뜻하지 않는다. current limit, energy reserve, grid code, coordination, commissioning tests가 중요하다. 각 Tesla 장비의 특정 기능 및 국가별 승인 범위는 별도 제조사 자료로 확인해야 한다.

| 서비스 | 물리 요구 | 검증 |
| --- | --- | --- |
| Peak shaving | 충분한 power와 duration | peak demand and energy reserve |
| Energy arbitrage | charge/discharge loss and price differential | net value with degradation |
| Frequency response | response time and headroom | event-specific power accuracy |
| Backup | available energy and qualified transfer behavior | duration, approved transition |
| Renewable smoothing | fast variable load and SOC feasibility | ramp rate and conservation |
| Data center buffering | power transient and grid constraints | site integration and reliability |

## 5. 실제 실행한 독립 dispatch energy model
Megablock 공식 nominal 수치(9.4MWh, 4.7MW, 91% RTE)를 **가상의 AC-side simplified storage model**에 사용했다. 초기 SOC 50%, reserve 20%, ηc=ηd=sqrt(.91), 15min×96 slots. 가상 load 3MW, 17–21시 6MW; 가격 00–06시 40, 17–21시 180, 나머지 90 USD/MWh. 실제 전력 시장 데이터 또는 Tesla dispatch 알고리즘이 아니다.

E_next=E+ηc P_charge Δt-P_discharge Δt/ηd.
0≤P≤rated, reserve≤E≤capacity. simultaneous charge/discharge 없음. 코드에서 energy conservation을 검사했다.

| Policy | Charge MWh | Discharge MWh | Loss MWh | End SOC MWh | Peak import MW | 가상 grid energy cost USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| none | 0.000 | 0.000 | 0.000 | 4.70 | 6.00 | 8820.00 |
| arbitrage_reserve | 4.927 | 7.174 | 0.573 | 1.88 | 7.70 | 7725.83 |
| peak_cap | 4.927 | 7.174 | 0.573 | 1.88 | 6.00 | 7725.83 |

~~~mermaid
xychart-beta
  title "Synthetic peak grid import (MW)"
  x-axis ["None","Arbitrage","Peak cap"]
  y-axis "MW" 0 --> 8
  bar [6,7.7,6]
~~~

**중요한 결과:** 저가 시간에 4.7MW 충전을 허용하면 기존 3MW 부하에 더해 site peak가 7.7MW가 된다. peak-cap heuristic은 충전 부하를 제한했지만 고가 시간에 reserve에 도달해 6MW 최대 부하가 다시 발생했다. 따라서 finite energy 때문에 4MW 목표를 지키지 못한다. 최종 SOC도 baseline 4.7MWh와 1.88MWh로 다르므로 표의 비용 차이는 동일 에너지 상태에서의 순수 수익이 아니다. 실제 경제성은 end-state value, degradation, tariff/demand charges, market rules, auxiliary loads, availability까지 포함해야 한다.

### 5.1 에너지 용량 제약
가상 4시간 동안 6MW 부하를 4MW로 제한하려면 AC discharge energy 8MWh가 필요하다. reserve 20%, full stored energy 9.4MWh, ηd=sqrt(.91)라는 모형에서 최대 AC delivery는 9.4×0.8×sqrt(.91)≈7.17MWh. 4시간 전체 peak cap은 불가능하다. 이는 왜 power rating과 energy duration을 모두 확인해야 하는지 보여준다.

## 6. Autobidder의 일반 최적화 관점
공식 제품 페이지는 forecast, scheduling, market bids 및 real-time telemetry integration을 설명한다. 실제 내부 optimization solver·objective weights·forecast accuracy는 알려지지 않았다.
개념적 목적함수: minimize Σ(price_t * grid_import_t * Δt + degradation_cost_t) + peak demand cost, subject to power/SOC/reserve/terminal state and market constraints. Forecast가 틀리면 schedule의 경제성과 reserve availability가 달라진다. 단순 가격 차익과 실제 delivered revenue를 구분한다.

~~~mermaid
flowchart TD
  A[Forecast market and site conditions] --> O[Constrained schedule proposal]
  B[Battery availability and warranty limits] --> O
  O --> R[Reviewed operation / dispatch]
  R --> M[Metered performance]
  M --> E[Forecast and schedule evaluation]
  E --> A
~~~
실제 시설을 조작하거나 grid control을 자동화하는 코드가 아닌 개념도다. VPP는 여러 분산 자원의 coordination이고 Autobidder는 시장/자원 운영의 제품이며 GFM은 inverter 동작 특성이다. 서로 다른 기능을 혼동하지 않는다.

## 7. 계통/데이터센터 통합
대규모 training infrastructure와 에너지 저장을 연결할 때 power transient, total energy, grid import capacity, redundancy, UPS 역할 및 energy availability를 분리한다. 예: 100MW 부하를 10분 동안 전량 공급하려면 이상적으로 16.67MWh, 2시간이면 200MWh. 동일 부하라도 시간 요구에 따라 storage sizing이 크게 달라진다. 실제 전력 손실, reserve, redundancy, grid permit은 추가다. BESS가 UPS·generator·grid connection 전체를 대체한다는 주장이 아니다.

## 8. 열과 안전성의 검증
| 분야 | 필요한 증거 |
| --- | --- |
| Cell/rack | qualified electrical & thermal tests; production trace |
| PCS | conversion efficiency and approved power-quality tests |
| BMS/EMS | state estimation and operating-limit evidence |
| Fire/safety | applicable standards and independent site approval |
| Site integration | protection coordination, interconnection test |
| Long-term | degradation, availability, repair and warranty definition |

UL 9540·9540A·1973, IEC 62619 등은 서로 다른 범위의 표준·시험이다. 공식 주문 페이지가 여러 인증/평가를 나열한다고 해서 모든 설치가 모든 지역 규제를 자동 충족하는 것은 아니다. 실제 installation-specific approval 확인이 필요하다.

## 9. DVP 제안
| ID | Test | Evidence | Product |
| --- | --- | --- | --- |
| ESS-01 | AC energy accounting | metering boundaries and calibration | NOT RUN |
| ESS-02 | power/energy availability | rated duration under approved conditions | NOT RUN |
| ESS-03 | SOC/reserve accuracy | reference energy and state trace | NOT RUN |
| ESS-04 | thermal | qualified temperature/load characterization | NOT RUN |
| ESS-05 | PCS response | approved grid-code tests | NOT RUN |
| ESS-06 | energy scheduling | independent offline forecast/constraint analysis | NOT RUN |
| ESS-07 | peak support | energy, power and duration coverage | NOT RUN |
| ESS-08 | site safety | independent installation approval | NOT RUN |
| ESS-09 | lifetime | capacity/efficiency degradation trend | NOT RUN |
| ESS-10 | service and recovery | availability definition and incident evidence | NOT RUN |

## 10. 출처
- [Tesla Megapack](https://www.tesla.com/megapack), [한국 페이지](https://www.tesla.com/ko_kr/megapack), Megablock 사양.
- [Megapack order details](https://www.tesla.com/megapack/design), 별도 구성 사양.
- [Powerwall specifications](https://www.tesla.com/powerwall), [Powerwall 3 technical specifications](https://energylibrary.tesla.com/docs/Public/EnergyStorage/Powerwall/3/InstallManual/BackupSwitch/en-us/GUID-EC527BC7-4750-4425-BBC4-DB8C000339B3.html).
- [Tesla Autobidder](https://www.tesla.com/autobidder).
- [Tesla Q3 2026 10-Q](https://www.sec.gov/Archives/edgar/data/1318605/000162828026066775/tsla-20260930.htm), 36GWh 배치.
- [Tesla Q3 2026 Update pp.6–7](https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q3-2026-Update.pdf).
- [기존 VPP 분석](가상발전소의배터리와정산_virtual-power-plants.md) · [기존 GFM 분석](전력망형성인버터의응답과한계_grid-forming-inverters.md).
