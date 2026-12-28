# Tesla Powershare · V2H/V2G · Solar Inverter · Solar Roof — 분산 에너지의 통합 설계

**기준일: 2026-12-28 KST.** 공개자료 기반 독립 엔지니어링 설계 검토. Tesla 내부 설계·실제 실험·제품 적합 판정이 아니다. 제조사 사양, 특허, 논문, 공개 보도와 교육용 계산을 구분한다. [독립 공통 실험 소스](../tesla-extended-technology-lab.js) · [실행 결과 JSON](../tesla-extended-technology-lab-results.json). 제품 시험은 NOT RUN. 실제 고전압·냉매·충전·계통·생산 설비 조작을 수행하지 않았다.

## 1. 공개 제품 상태
Tesla 공식 Powershare 페이지(2026-12-28 조회)는 Cybertruck과 2026-10-01 이후 주문한 신규 Model 3/Y의 적용 가능성을 설명한다. 실제 호환성은 모델/시장/하드웨어/각주 및 차량 표시를 확인해야 한다. **Powerwall과 함께 구성하는 경우와 Powerwall 없는 경우를 구분**한다. 공식 설명상 Powerwall 없이 Home Backup을 사용하는 구성은 Cybertruck, Powerwall 3와 결합하는 구성은 호환 Cybertruck·Model 3·Model Y이다. Grid Support는 일부 시장 Cybertruck 대상이며 Model 3/Y의 동일 기능 지원을 뜻하지 않는다. 미국 사양 및 지역 조건을 한국 설치 가능성으로 확대 해석하지 않는다.

| 제품/기능 | 공식 공개 사양 또는 조건 |
| --- | --- |
| Powershare | 최대 연속 실전력 11.52kW, nominal 240VAC(미국 사양) |
| Cybertruck home backup | 30kWh/day 가정에서 최대 충전 차량 3일 이상이라는 회사 예시 |
| Powerwall 3 | 13.5kWh usable, 최대 11.5kW continuous, 6 MPPT solar inputs(미국 공식 페이지) |
| Standalone Solar Inverter | 3.8/5/5.7/7.6kW 모델, 공식 지원 페이지의 4 MPPT 및 240V CEC efficiency 98% 표기 |
| Solar Roof / panels | DC 태양광 발전원과 inverter 통합 |
| Grid Support | 지역과 프로그램에 따라 승인된 V2G 서비스 |

제품 세부 revision에 따라 MPPT 수, 계통 규격, 전압·출력 및 설치 요건이 다르다. 2026년 8월 회사의 Cybertruck Powershare 안내는 해당 당시 제품 구성을 설명하고 12월 공식 페이지는 이후 Model 3/Y 호환성 범위를 별도로 제시한다.

## 2. V2L / V2H / V2G
| 방식 | 의미 | 시스템 경계 |
| --- | --- | --- |
| V2L | 차량에서 개별 부하에 전력 제공 | compatible outlet/adapter |
| V2H | 차량 에너지로 주택 부하 지원 | 승인된 backup system 및 isolation |
| V2G | 차량 에너지를 계통 서비스에 활용 | grid interconnection, metering, program eligibility |
| VPP | 분산 자원의 집합 운영 | scheduling, availability, measurement and settlement |

기능 이름이 비슷해도 실제 허가·설비·운영 조건은 다르다. Tesla의 2026-08-17 공식 설명은 차량 내 inverter를 통한 DC→AC 변환 및 home backup과 grid support를 소개한다. 실제 회로 topology, power-switching sequence, protection settings은 비공개이며 설치 지침으로 사용하지 않는다.

~~~mermaid
flowchart TD
  S[PV generation] --> I[Compatible inverter]
  I --> H[Home electrical load - conceptual]
  V[Compatible vehicle energy] --> B[Approved bidirectional interface]
  B --> H
  W[Stationary battery] <--> H
  G[Utility grid] <--> A[Approved interconnection and isolation]
  A <--> H
  M[Metered energy and reserve requirements] -.-> B
  M -.-> A
~~~
개념적인 에너지 흐름이며 실제 Tesla wiring diagram, 보호 회로, 현장 설치 설계가 아니다. 전기 설비는 지역 법규와 인증 및 자격 있는 설치자가 필수이다.

## 3. Power와 energy의 관계
11.52kW는 순간/연속 출력 상한이지 공급 가능한 에너지 저장량이 아니다. backup duration≈usable energy×conversion efficiency / daily load. 차량 사용을 위한 reserve, SOC, temperature, available power, inverter standby loss, 부하 surge 및 배터리 노화를 별도 고려한다.

## 4. 실행한 home backup 모델
가상 available DC energy 40/70/100kWh, 90% conversion, daily load 10/20/30kWh. 이 숫자는 Tesla 차량 pack capacity나 실제 backup 측정값이 아니다.

| Available DC kWh | Daily load kWh | Ideal backup days |
| ---: | ---: | ---: |
| 40 | 10 | 3.60 |
| 40 | 20 | 1.80 |
| 40 | 30 | 1.20 |
| 70 | 10 | 6.30 |
| 70 | 20 | 3.15 |
| 70 | 30 | 2.10 |
| 100 | 10 | 9.00 |
| 100 | 20 | 4.50 |
| 100 | 30 | 3.00 |

가상 100kWh에서 30kWh/day, 90% 효율이면 3일이다. 100kWh라는 가상의 usable energy를 특정 Tesla 차량의 배터리 사양으로 인용해서는 안 된다. actual load profile의 최대 전력도 동시에 정격을 만족해야 한다. 정전 중 차량이 주차되어 있지 않으면 차량 에너지를 사용할 수 없다.

## 5. 태양광 셀의 I-V/P-V 특성
태양광 module의 전력 P(V)=V I(V). 이상화된 단일 diode model에서는 photocurrent, diode current, series/shunt resistance, temperature 등이 I-V curve를 결정한다. 최대 전력점은 dP/dV=I+V dI/dV=0인 지점이다. MPPT(Maximum Power Point Tracking)는 조건 변화에서 동작점을 추적하려는 기능이다. 여러 MPPT는 서로 다른 방향/일사/온도 조건의 string을 분리해 운용할 가능성이 있지만 실제 shade, module mismatch, optimizer 구성 등에 따라 효과가 달라진다. Tesla의 내부 MPPT 알고리즘과 string 연결 규격은 분석하지 않았다.

## 6. DC/AC ratio, clipping, efficiency
태양광 DC nameplate와 inverter AC rating은 다르다. DC power가 inverter capacity보다 높으면 일부 시간에 출력이 제한될 수 있다. 연간 설계에서는 일사, 경사·방향, 온도, 음영, degradation, clipping, conversion 및 전력 사용/수출 조건을 모델링한다. CEC efficiency 98%는 특정 표준화된 성능 지표이며 모든 시간의 일정 효율이라는 의미가 아니다.

## 7. 실행한 PV clipping 모델
15분 간격 96개 slot, 06–18시 이상화된 sinusoidal irradiance profile. DC 6/9/12kW, AC 5/7.6kW, 일정 효율 98% 가정. Tesla의 실제 날씨·PV·인버터 동작 측정이 아닌 독립 에너지 accounting이다.

| DC kW | AC limit kW | DC energy kWh | Unclipped AC kWh | Delivered AC kWh | Clipped kWh |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | 5 | 45.82 | 44.90 | 42.43 | 2.47 |
| 6 | 7.6 | 45.82 | 44.90 | 44.90 | 0.00 |
| 9 | 5 | 68.73 | 67.36 | 48.83 | 18.53 |
| 9 | 7.6 | 68.73 | 67.36 | 64.07 | 3.29 |
| 12 | 5 | 91.64 | 89.81 | 51.71 | 38.10 |
| 12 | 7.6 | 91.64 | 89.81 | 71.65 | 18.16 |

~~~mermaid
xychart-beta
  title "Synthetic daily solar clipping"
  x-axis ["6/5","6/7.6","9/5","9/7.6","12/5","12/7.6"]
  y-axis "kWh" 0 --> 40
  bar [2.475,0,18.529,3.287,38.096,18.159]
~~~

9kW DC와 5kW AC의 가상 조건에서는 18.53kWh clipping, 7.6kW AC에서는 3.29kWh clipping이다. 실제 발전량·제품 구매·설치 용량의 추천값으로 사용할 수 없다. 실측과 비용, 현지 계통 조건을 검토해야 한다.

## 8. Grid interaction과 안전성
전력망이 연결된 상태와 정전 backup 상태는 상이한 승인 조건을 가진다. 독립적인 계통 interconnection, protection, islanding management, power quality, metering, reserve availability의 증거가 필요하다. Tesla Solar Inverter 공식 기술 사양은 IEEE 1547/1547.1 준수에 특정 site controller 구성 조건을 명시한다. 제품의 자체 인증 설명을 모든 설치 조건의 적합 판정으로 바꾸지 않는다.

## 9. 통합 에너지 운영 지표
| Metric | 정의 |
| --- | --- |
| PV production | 측정 경계가 정의된 kWh |
| Self-consumption | 발생한 PV 중 현장 사용량의 비율 |
| Backup availability | 정전 시 호환 저장원 및 reserve의 이용 가능성 |
| Peak demand | 정해진 계량 interval의 maximum import |
| Conversion efficiency | 정의한 input/output energy ratio |
| Grid support delivery | 계약된 event의 실제 검증 전력/에너지 |
| Battery impact | throughput, temperature, degradation and usage |
| Availability | site/vehicle/program status의 분모 |

동일 배터리 reserve를 이동, backup 및 시장 서비스에 중복 배정하지 않는다. 경제성 또는 수익을 보장하지 않으며 기존 [Megapack·전력망 운영](테슬라메가팩과전력망운영_tesla-energy-systems2026.md)의 독립 dispatch model과 연결한다.

## 10. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| DER-01 | Vehicle/configuration compatibility | official variant and region eligibility | NOT RUN |
| DER-02 | Continuous power | approved boundary measurement | NOT RUN |
| DER-03 | Available backup energy | meter, reserve and load accounting | NOT RUN |
| DER-04 | PV conversion | controlled DC/AC energy and efficiency | NOT RUN |
| DER-05 | MPPT and clipping | approved irradiance/operating measurements | NOT RUN |
| DER-06 | Backup state transition | qualified site test and state evidence | NOT RUN |
| DER-07 | Interconnection | independent applicable grid approval | NOT RUN |
| DER-08 | Metering | calibration and energy reconciliation | NOT RUN |
| DER-09 | Thermal and lifetime | qualified environmental and aging data | NOT RUN |
| DER-10 | Service availability | vehicle/site/program availability and recovery | NOT RUN |

## 11. 출처
- [Tesla Powershare 공식 페이지](https://www.tesla.com/powershare), 호환 조건 및 출력.
- [Tesla Powershare Support](https://www.tesla.com/support/powershare).
- [Tesla Powershare Helps You Get More from Your Cybertruck, 2026-08-17](https://www.tesla.com/learn/powershare-helps-you-get-more-cybertruck), bidirectional technology와 당시 구성.
- [Tesla Powerwall](https://www.tesla.com/powerwall), Powerwall 3 사양.
- [Tesla Solar Inverter support](https://www.tesla.com/support/energy/solar-inverter/tesla-solar-inverter), 공식 사양.
- [Solar Inverter technical specifications](https://energylibrary.tesla.com/docs/Public/Solar/Inverter/InstallManual/en-us/GUID-B09576E6-B7A7-4884-9EEB-884792F4B47C.html), 특정 site-controller 구성의 표준 적용 조건.
