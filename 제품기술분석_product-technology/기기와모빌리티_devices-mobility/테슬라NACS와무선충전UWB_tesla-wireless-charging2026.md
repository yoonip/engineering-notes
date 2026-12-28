# Tesla NACS · SAE J3400 · 무선충전 · UWB 위치 정렬 — 인터페이스와 검증

**2026-12-28 KST · 공개 근거 기반 독립 설계 검토.** Tesla 내부 문서나 직원의 실제 의견, 실물 제품 적합 판정이 아니다. 공식 발표/시험/규제 기록과 독립 연구, 일반 공학 이론 및 가상 모델을 구분한다. [공통 실험 소스](../tesla-deep-systems-lab.js) · [실행 결과 JSON](../tesla-deep-systems-lab-results.json). 제품 DVP는 NOT RUN이며 실제 Tesla 차량·설비에 접속하거나 물리적인 시험을 수행하지 않았다.

## 1. 공식 사건 타임라인과 규제 범위
| 날짜 | 공개 근거 | 의미 |
| --- | --- | --- |
| 2022-11-11 | Tesla NACS 설계 공개 블로그 | 전기차 charging connector 생태계 개방 |
| 2023-12-18 | SAE J3400_202312 발행 | NACS coupler 기술 표준화 |
| 2024-08-13 | SAE J2954_202408 개정 | light-duty wireless power transfer의 일반 기준 |
| 2024-09-30 | SAE J3400_202409 개정, Tesla CAD/specification SAE 이동 | 현행 확인한 RP의 공개 범위 |
| 2026-02-18 | FCC OET ET Docket 25-101 order 채택·공개 | Tesla UWB positioning 관련 특정 규정 waiver |
| 2026-02-21 | electrive 보도 | Cybercab 관련 무선충전 개발 맥락, 실제 보급률 미확인 |

FCC 공식 order의 첫 페이지 이미지를 확인하였다. Tesla의 UWB positioning system에 적용되는 미국 47 CFR 15.519(a) 및 (a)(2)의 특정 handheld/outdoor-infrastructure 제약에 대한 예외를 허용했다. 이 결정은 무선충전 전력 시스템 전체의 안전·효율·양산·상용 운용 승인이나 한국 내 허가가 아니다. FCC 문서의 scope는 일반 EV positioning이고 공개 기사에서 Cybercab과 연결된다. 현재 실제 Cybercab WPT의 제품 정격, 충전 효율, 차량 적용 비중, installed site 및 양산 status는 이번 확인 자료만으로 확정하지 못한다.

## 2. Conductive charging과 NACS
SAE J3400_202409 공개 scope는 하나의 coupler에서 단상 AC 및 DC conductive power transfer를 지원하는 physical/electrical/functional/safety/performance requirements를 다룬다. Tesla는 2024-09-30 이후 technical specification 및 CAD를 SAE RP로 옮겼다고 공식 지원 페이지에 명시한다. 공개 scope를 확인했으며 유료 표준 전문을 모두 검토하지 않았다.

| 계층 | 검증 대상 |
| --- | --- |
| Mechanical | mating compatibility, durability |
| Electrical | applicable voltage/current/temperature ratings |
| Communication | version-specific interoperability |
| Vehicle conversion | AC onboard/DC path differences |
| Site | aggregate power and approved electrical requirements |
| User interaction | charge state, error clarity, supported vehicles |

NACS의 물리 connector와 충전 서비스, 실제 차량의 charge protocol, payment/authentication, 충전기 output rating을 동일한 사양으로 보지 않는다. 특정 차량이나 어댑터가 표준 이름을 지원해도 모든 site에서 기능이 보장된다는 뜻은 아니다. 한국 및 다른 시장의 충전 규격은 현지 인증과 차량·충전기 공식 지원 범위를 확인해야 한다.

## 3. Wireless Power Transfer(WPT)의 일반 구조
~~~mermaid
flowchart LR
  A[Site electrical power] --> B[Approved transmitter power conversion]
  B --> C[Magnetic coupling]
  C --> D[Vehicle receiver and conversion]
  D --> E[Battery energy boundary]
  P[Position and compatibility evaluation] -.-> C
  S[Approved safety and thermal requirements] -.-> B
  S -.-> D
~~~
이 개념도는 일반 WPT의 에너지 흐름이며 Tesla의 실제 coil, frequency, resonance circuit, control method, electrical installation 또는 safety interlock 구현이 아니다.

상호 인덕턴스 M=k sqrt(L1 L2). coupling coefficient k는 위치, 방향, 공극, 구조물, magnetic materials에 영향을 받는다. 하지만 M만으로 WPT efficiency를 결정할 수 없으며 compensation, switching loss, conductor loss, load, thermal behavior 및 operating conditions가 추가된다. 실제 coil 설계·회로 제작·RF 설정을 제공하지 않는다.

SAE J2954_202408 공개 scope는 interoperability, EMC/EMF, minimum performance, safety, testing 및 light-duty charging levels up to 11kVA를 다룬다. 이 수치를 Tesla Cybercab의 실제 출력으로 바꾸지 않는다. kVA는 apparent power이며 kW와 무조건 같지 않다.

## 4. 위치 정렬과 UWB의 의미
FCC order는 차량과 지면 pad 사이에서 positioning에 사용하는 UWB를 다룬다. 문서는 접근 시 Bluetooth를 통한 pad discovery 및 데이터 교환과 UWB positioning을 설명한다. 구체적인 실제 통신·인증 구현, RF 채널, 신호 구조, 정렬 기준, 시스템 제어 interface는 여기서 분석하거나 제공하지 않는다.
일반적인 electromagnetic wave의 ideal propagation time은 d/c. 위치 추정 실제 오차에는 clock uncertainty, multipath, antenna delay, environment, geometric observability 및 calibration이 영향을 미친다.

| 가상 거리 m | Ideal one-way ns | Ideal round-trip ns |
| ---: | ---: | ---: |
| 0.1 | 0.334 | 0.667 |
| 0.5 | 1.668 | 3.336 |
| 1 | 3.336 | 6.671 |
| 2 | 6.671 | 13.343 |

이 표는 물리 상수의 단순 산술이며 Tesla ranging 성능 또는 protocol measurement가 아니다. 실제 wireless power system은 alignment, vehicle compatibility, independent safety/thermal/EMC requirements가 함께 충족되어야 한다.

## 5. 실제 실행: WPT energy boundary
가상 battery-side delivered energy E와 system efficiency η에서 source energy=E/η, loss=E/η−E. 실제 WPT나 conductive 제품의 measured efficiency가 아니며 80/90/95% 가정만 비교한다.

| Delivered kWh | Hypothetical efficiency | Source kWh | Loss kWh |
| ---: | ---: | ---: |
| 20 | 80% | 25.000 | 5.000 |
| 20 | 90% | 22.222 | 2.222 |
| 20 | 95% | 21.053 | 1.053 |
| 40 | 80% | 50.000 | 10.000 |
| 40 | 90% | 44.444 | 4.444 |
| 40 | 95% | 42.105 | 2.105 |
| 60 | 80% | 75.000 | 15.000 |
| 60 | 90% | 66.667 | 6.667 |
| 60 | 95% | 63.158 | 3.158 |

~~~mermaid
xychart-beta
  title "Illustrative loss for 60 kWh delivered"
  x-axis ["80%","90%","95%"]
  y-axis "kWh" 0 --> 15
  bar [15,6.667,3.158]
~~~
동일 60kWh 전달이라도 가정한 η에 따라 손실이 다르다. 실제 charging session에서는 grid meter, transmitter input, receiver output, battery stored energy, auxiliary consumption을 구별한다. 단일 정격 효율로 연간 energy use를 산정하지 않는다.

## 6. Robotaxi 운영과 자동 충전의 연결
무선충전은 사용자의 물리 connector 결합 작업을 줄일 가능성이 있으나 site availability, parking/position alignment, charging dwell time, weather/environment, inspection and maintenance, backup charging option 및 independent safety qualification이 필요하다. 실제 Tesla 운영 방식이나 자동 차량 이동/충전 제어 구현을 가정하지 않는다. [기존 FSD·Robotaxi 보고서](../AI와로봇_ai-robotics/테슬라FSD와로보택시시스템_tesla-autonomy2026.md)의 fleet capacity와 [V4 Supercharger](테슬라V4슈퍼차저의전력배분_tesla-v4-charging2026.md)의 site energy budget을 연결해 읽는다.

## 7. 요구사항과 책임 경계
| 요구 | 근거 |
| --- | --- |
| Compatibility | approved vehicle/site/region variants |
| Alignment | independent reference and measurement uncertainty |
| Power performance | calibrated meters and defined boundaries |
| Thermal | qualified operating range and component temperature |
| EMC/EMF | independent applicable compliance reports |
| Safety | approved complete system qualification |
| Serviceability | inspection, documented recovery and availability |

Regulatory waiver, equipment certification, charging-system compliance, site approval, operating service launch는 별개의 단계다. 하나의 문서로 모두 통과했다고 주장하지 않는다.

## 8. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| WPT-01 | Standard applicability | versioned vehicle/site/jurisdiction matrix | NOT RUN |
| WPT-02 | Conductive interoperability | approved coupler/interface evidence | NOT RUN |
| WPT-03 | Positioning accuracy | independent reference under qualified conditions | NOT RUN |
| WPT-04 | Wireless transfer performance | calibrated boundary energy measurements | NOT RUN |
| WPT-05 | Thermal margin | qualified component and system results | NOT RUN |
| WPT-06 | EMC/EMF | independent accredited compliance evidence | NOT RUN |
| WPT-07 | System safety | approved full-system qualification | NOT RUN |
| WPT-08 | Environmental durability | authorized environmental and lifetime evidence | NOT RUN |
| WPT-09 | Service availability | defined site/session and maintenance metrics | NOT RUN |
| WPT-10 | Regulatory closure | all applicable product and installation approvals | NOT RUN |

## 9. 출처
- [Tesla, Opening the North American Charging System, 2022-11-11, updated 2024-09-30](https://www.tesla.com/ko_kr/blog/opening-north-american-charging-system).
- [Tesla Charging & Adapter Product Guides](https://www.tesla.com/support/charging/product-guides).
- [SAE J3400_202409](https://saemobilus.sae.org/standards/j3400_202409-north-american-charging-system-nacs-electric-vehicles), 공개 scope.
- [SAE J2954_202408](https://saemobilus.sae.org/standards/j2954_202408-wireless-power-transfer-light-duty-plug-electric-vehicles-alignment-methodology), 공개 scope.
- [FCC ET Docket No. 25-101 Order, adopted/released 2026-02-18](https://docs.fcc.gov/public/attachments/DA-26-168A1.pdf), 첫 페이지 이미지 및 본문 확인.
- [electrive, 2026-02-21 Cybercab inductive charging reporting](https://www.electrive.com/2026/02/21/teslas-cybercab-clears-key-regulatory-step-for-inductive-charging/), 기술 개발 관련 보도.

**검토 결론:** 연결 편의성뿐 아니라 위치 정렬, energy efficiency, thermal, interoperability, regulatory and independent safety evidence까지 통합하는 것이 설계 책임자의 문제이다. 실제 무선충전 제품에 대한 미공개 상태와 승인을 추정하지 않는다.
