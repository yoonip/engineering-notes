# Tesla 4680 · LFP · BMS · 제조 — 배터리 셀부터 시스템 양산까지

**기준일 2026-12-28 KST.** 공개 자료를 바탕으로 한 독립 엔지니어링 리더의 설계 검토. 실제 Tesla 내부 문서·장비 시험·제품 적합 판정이 아니다. 공개 사양, 회사 전망, 독립 보도, 설명용 모델을 구분한다. 관련 [실행 코드](../tesla-systems-engineering-lab.js)와 [실제 실행 결과](../tesla-systems-engineering-lab-results.json)는 공통 실험에 통합했다. 모든 실제 Tesla product test는 NOT RUN이다.

## 1. 최신 공개 현황
Tesla Q3 2026 update p.7에서 Texas 4680 연간 설치 능력 >40GWh, Nevada LFP 7GWh 초기 ramp, Texas cathode materials 10GWh 및 lithium refining 30GWh 초기 ramp를 보고했다. Berlin 4680은 건설 단계다. 최초 자체 LFP 셀 기반 Megapack 출하도 회사가 보고했다. 설치 능력·계획 수율·현재 생산률·출하량은 다르다. 4680 생산 확대가 Semi·Cybercab·Model Y의 공급을 지원한다는 회사 설명을 실제 공급 비중으로 바꾸지 않는다.

2026-09-01 회사의 배터리 기술 소개는 자체 4680의 high-nickel 계열 cathode 및 별도 LFP 적용을 설명한다. **4680은 원통형 셀의 외형 규격이며 화학 조성이 아니다.** 셀의 지름·길이와 cathode/anode chemistry, 전압, 저장 에너지, 구조, 공정은 별개이다.

## 2. 셀의 내부 구조와 전기화학
~~~mermaid
flowchart LR
  A[Active materials] --> E[Electrode coating and current collectors]
  E --> S[Separator and electrolyte system]
  S --> C[Cell assembly and formation]
  C --> P[Pack integration]
  P --> B[BMS and thermal management]
  B --> Q[Vehicle / stationary system]
~~~
일반 배터리 제조 개념도. 실제 Tesla 공정 recipe, 재료 배합·온도·기계 설비·수율은 비공개이다.

충전 시 lithium-ion 이동 및 전자의 외부 회로 이동, 방전 시 반대 방향의 과정으로 에너지가 제공된다. Cathode material은 전압·용량·열 안정성과 관련되고 anode, electrolyte, separator, current collectors의 조합이 수명과 출력에 영향을 미친다. 단일 특성만으로 어느 화학계가 모든 제품에서 우수하다고 판단하지 않는다.

| 요소 | 일반적인 의미 | 검증 |
| --- | --- | --- |
| NMC/high-nickel layered oxide | 높은 에너지 밀도 지향 | cycle life, thermal stability, chemistry-specific limits |
| LFP | 내구성과 비용·재료 조건의 선택지 | temperature-dependent power and capacity |
| Anode/electrolyte | charge transport, interface reactions | impedance, aging, consistency |
| Separator | 물리적 분리와 이온 이동 | integrity, quality and qualified safety |
| Current collector | 전류 이동과 내부 저항 | resistance, weld/contact quality |
| Cell can | 기계 보호 및 열 경로 | dimensional tolerance, sealing and approved qualification |

## 3. 2170과 4680 외형의 정량 비교
원통형 외부 기하 V=πr²h, A=2πrh+2πr². 2170을 21mm×70mm, 4680을 46mm×80mm의 이상적인 원통으로 모델링했다.

| Format | 외부 체적 cm³ | 외부 표면적 cm² | A/V mm^-1 |
| --- | ---: | ---: | ---: |
| 2170 | 24.245 | 53.109 | 0.2190 |
| 4680 | 132.952 | 148.849 | 0.1120 |

4680의 외형 체적은 2170의 약 5.48배, 표면적/체적은 약 0.51배이다. 실제 내부 활물질 체적, 저장 에너지, pack energy density, 열 안정성을 외부 기하만으로 결정할 수 없다.

~~~mermaid
xychart-beta
  title "Ideal cylindrical external volume"
  x-axis ["2170","4680"]
  y-axis "cm3" 0 --> 140
  bar [24.245,132.952]
~~~

큰 셀은 같은 총 에너지 조건에서 셀 수·연결부 수 감소 가능성이 있는 반면 내부 열 경로와 품질 관리 요구가 달라질 수 있다. 단순 기하로 가격, 충전 속도, 수명, 안전성을 확정하지 않는다.

## 4. Tabless와 전극 제조
일반 current collector의 전류 이동 거리가 길어지면 저항·발열이 커질 수 있다. distributed current collection은 전류 경로를 분산시키는 방향이다. 제조 및 열 성능은 접합 품질, 균일성, 실제 내부 경로, electrode area, 물질 조성, cell design에 따라 달라진다. Dry electrode는 용매를 이용한 전극 공정의 건조·회수 요구를 줄일 잠재력이 있지만 균일도·접착·균열·생산율 및 품질 관리가 중요하다. 본 보고서는 실제 Tesla 2026년 dry electrode 적용 비중·공정 조건·원가 절감치를 확인하지 못했다. 셀 제조 recipe나 위험한 실험 절차는 제공하지 않는다.

## 5. 전기 모델과 BMS
일반적인 1-RC equivalent circuit의 단순 형태:
V_terminal=OCV(SOC)-I*R0-Vp (방전 전류 양의 관례), dVp/dt= -Vp/(RpCp)+I/Cp.
Coulomb counting: SOC(t)=SOC(t0)-∫I dt/Q_nominal (일관된 단위 및 효율 가정). 실물에서는 current offset, usable capacity drift, temperature, cell imbalance, hysteresis, aging으로 오차가 누적된다.

| 지표 | 정의 | 주의 |
| --- | --- | --- |
| SOC | state of charge, 잔여 충전 상태 | 직접 측정값이 아닌 추정치 |
| SOH | state of health | capacity vs impedance 등 정의 필요 |
| SOP | state of power | 온도/SOC/전압·전류 제약 의존 |
| Internal resistance | 특정 조건의 전압/전류 응답 | 주파수·SOC·온도 의존 |
| Coulombic efficiency | charge 대비 discharge Ah | 에너지 효율과 다름 |

~~~mermaid
flowchart TD
  S[Voltage current temperature sensors] --> M[State estimator]
  M --> L[Approved operating limits]
  S --> D[Diagnostic monitoring]
  D --> L
  L --> C[Charge / discharge system contract]
  M --> H[State reporting and service evidence]
~~~
일반 BMS 기능 개념도이며 Tesla firmware, limit, protection algorithm 또는 통신 구현이 아니다. 보호 기능과 고전압 장비에 대한 조작·개조를 권하지 않는다.

## 6. 열·노화·팩 구조
저항 발열 Qdot≈I²R은 단순 항이며 electrochemical reversible heat와 다른 손실을 제외한다. 셀마다 내부 저항과 용량이 다르면 전류/온도 분포가 달라진다. 단순히 평균 온도를 만족해도 hottest cell과 thermal gradient가 문제일 수 있다. cycle aging과 calendar aging을 구분하고, equivalent full cycles만으로 수명을 보장하지 않는다.
구조 배터리 pack은 전기·열·기계 요구의 공동 최적화 문제다. stiffness, collision qualification, water/dust ingress, repairability, thermal expansion, service procedure를 구분한다. 실제 Tesla 모든 모델이 동일 structural pack을 사용한다고 단정하지 않는다.

## 7. 제조 공정과 품질 추적
| 단계 | 검토 지표 |
| --- | --- |
| incoming materials | lot identity, independent material quality |
| electrode | thickness/mass uniformity and process capability |
| cell assembly | dimensional and joining consistency |
| formation/aging | electrical characterization and screening |
| module/pack | electrical isolation, joints, traceability |
| EOL | approved functional checks, configuration manifest |
| field feedback | failure mode, lot/version, corrective evidence |

이는 교육용 공정 구조이며 실제 설비 setpoint나 전기화학 제작 지침이 아니다. QA의 핵심은 lot-level traceability와 공정 변화 후 regression이다.

## 8. OEE(Overall Equipment Effectiveness) 실제 계산 실험
Availability×Performance×Quality. 가상의 1000개 이상적 생산 슬롯에서 아래와 같이 계산했다. 데이터는 실제 Tesla line statistics가 아니다.

| 가동률 | 성능률 | 품질률 | OEE | 가상 양품 수 |
| ---: | ---: | ---: | ---: | ---: |
| 80% | 85% | 95% | 64.60% | 646.0 |
| 80% | 85% | 99% | 67.32% | 673.2 |
| 80% | 95% | 95% | 72.20% | 722.0 |
| 80% | 95% | 99% | 75.24% | 752.4 |
| 90% | 85% | 95% | 72.67% | 726.8 |
| 90% | 85% | 99% | 75.73% | 757.4 |
| 90% | 95% | 95% | 81.22% | 812.3 |
| 90% | 95% | 99% | 84.64% | 846.5 |
| 95% | 85% | 95% | 76.71% | 767.1 |
| 95% | 85% | 99% | 79.94% | 799.4 |
| 95% | 95% | 95% | 85.74% | 857.4 |
| 95% | 95% | 99% | 89.35% | 893.5 |

95%×95%×99%=89.35% 정도이다. 공정 병목, 설비 downtime, 재작업, scrap, 검사 및 자재 제한을 함께 분석해야 한다. 설치 capacity 40GWh가 실제 판매 가능 cell 40GWh를 뜻하지 않는다. 예를 들어 가상의 nominal capacity C, utilization u, yield y에서 good output=C*u*y로 놓을 수 있지만 공식 installed capacity의 정의와 중복 반영 여부를 확인해야 한다.

## 9. 공급망 통합과 비용·검증
Tesla가 자체 셀·양극재·리튬 정제·팩을 함께 개발하는 방향은 공급망과 설계 사이의 feedback를 짧게 할 가능성이 있다. 그러나 chemistry change가 cell electrical behavior, BMS calibration, thermal system, manufacturing yield, homologation에 미치는 영향도 함께 관리해야 한다.

| 변경 | 검증 handoff |
| --- | --- |
| raw material supplier | incoming quality and cell qualification |
| electrode / cell geometry | electrical/thermal/mechanical reliability |
| pack assembly | traceability, approved isolation and integrity |
| BMS firmware | calibration/compatibility and regression |
| site ramp | stable throughput, first-pass yield, EOL evidence |

## 10. DVP 제안
| ID | 항목 | 필요한 증거 | Product |
| --- | --- | --- | --- |
| BAT-01 | capacity | qualified controlled charge/discharge characterization | NOT RUN |
| BAT-02 | resistance | defined SOC/temperature pulse or impedance test | NOT RUN |
| BAT-03 | SOC/SOH estimator | independent reference and error distribution | NOT RUN |
| BAT-04 | thermal distribution | instrumented approved test and uncertainty | NOT RUN |
| BAT-05 | calendar/cycle aging | repeated long-term controlled data | NOT RUN |
| BAT-06 | cell consistency | lot statistics and traceability | NOT RUN |
| BAT-07 | structural/pack integrity | authorized standards testing | NOT RUN |
| BAT-08 | EOL yield | defect and rework accounting | NOT RUN |
| BAT-09 | supplier change | qualification and compatibility | NOT RUN |
| BAT-10 | system performance | controlled vehicle/storage energy evidence | NOT RUN |

셀·팩 시험은 화재 및 감전 위험이 있으므로 전문 설비·승인 절차·적합한 안전 인력이 필요하다. 교육용 코드의 계산을 실제 제품 안전 증거로 간주하지 않는다.

## 11. 출처
- [Tesla Q3 2026 update pp.6–7](https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q3-2026-Update.pdf), 생산 상태 및 설치 능력.
- [Tesla 2026 Q3 10-Q](https://www.sec.gov/Archives/edgar/data/1318605/000162828026066775/tsla-20260930.htm).
- [Tesla, Engineering Vehicle Batteries, 2026-09-01](https://www.tesla.com/learn/engineering-tesla-vehicle-batteries-safety-durability-longevity), 공개 셀·재료 설명; 검색 추출 내용 및 공개 페이지 확인.
- [US DOE Vehicle Technologies Office](https://www.energy.gov/eere/vehicles/batteries), 배터리 연구의 일반적인 기술 배경.
- [기존 전기차 배터리와 충전 비교 글](전기차배터리의충전곡선_ev-batteries2026.md).
