# Tesla 21V-035 eMMC 마모 리콜 — NAND·FTL·파일시스템·제품 수명과 Failure Analysis

**2026-12-29 KST · 독립 엔지니어링 설계 검토.** 회사 공식 자료·규제기관 문서·역사적 공개 발표·일반 공학 이론과 가상 실험을 구분한다. Tesla 내부 설계 문서나 실제 직원의 판단을 대변하지 않는다. [공통 실행 코드](../tesla-reliability-perception-lab.js) · [실행 결과](../tesla-reliability-perception-lab-results.json). 코드 재실행과 74개 assertion 결과 일치 확인. 실제 차량·칩·센서·배터리의 제품 검증은 NOT RUN이다.

## 1. 사건과 공식 범위
2021-01-29 제출된 Tesla Part 573 recall report 21V-035의 1,2,4쪽 페이지 이미지 및 chronology 텍스트를 대조하였다. 초기 Model S/X의 MCU에 장착된 Hynix 8GB eMMC의 누적 wear와 관련된다. 이는 2022년 CPU 과열 22V-296과 다른 고장 메커니즘이며, 현재 모든 Tesla 차량이 동일 문제를 가진다는 뜻이 아니다.

| 공식 기록 | 내용 |
| --- | --- |
| Recall campaign | 21V-035 / Tesla SB-21-21-001 |
| Submission | 2021-01-29 |
| Potential population | 134,951 |
| 대상 | 일부 2012–2018 Model S 및 2016–2018 Model X |
| 플랫폼 | NVIDIA Tegra 3 기반 MCU, Hynix 8GB NAND eMMC |
| 예외 | Intel Atom 기반으로 업그레이드한 차량은 제외 |
| P/E rating | 해당 report에서 3,000 program/erase cycles |
| 문제 | 누적 마모로 filesystem integrity 및 표시 관련 기능에 영향 |
| 조치 | OTA 기능 보완 및 Micron 64GB eMMC 장착 daughterboard 교체 |

보고서의 잠재 대상 수와 실제 malfunctions 발생 수를 혼동하지 않는다. report의 estimated percentage with defect 100%는 해당 wear-out condition의 잠재적 적용 범위이며 134,951대 전부가 이미 고장났다는 의미가 아니다. 현재 개별 차량의 대상 여부는 공식 VIN recall 확인과 Tesla Service를 이용해야 한다.

## 2. 실제 조사 경과
| 날짜 | 공식 chronology의 요약 |
| --- | --- |
| 2020-06-22 | NHTSA preliminary evaluation PE20-010 개시 |
| 이후 수개월 | 제조사 정보 제공: 모집단·complaints·repair·storage wear 및 firmware 관련 자료 |
| 2020-11 | Engineering Analysis EA20-003으로 확대 |
| 2021-01-13 | NHTSA의 잠정 판단 및 recall 요청 |
| 2021-01-27 | Tesla가 규제기관 판단과 견해 차이를 설명하고 voluntary recall 결정 |
| 2021-01-29 | Part 573 report 제출 |

당시 회사는 wear condition을 defect 또는 unreasonable risk로 보는 판단에 이견을 제시했지만 recall을 실시했다. 규제기관 기록을 생략하거나 제조사 입장만으로 결론을 바꾸지 않는다.

## 3. NAND와 eMMC의 차이
NAND flash는 nonvolatile storage medium이다. 전하 상태를 이용한 데이터 저장은 program/erase cycle, retention, read disturb, temperature 등의 제약을 가진다. eMMC는 NAND와 controller를 패키지에 통합한 managed storage interface이다. 실제 해당 부품의 physical page/block size, controller algorithm, NAND technology, reserved area는 여기서 확인하지 않았다.

~~~mermaid
flowchart TD
  A[Application writes] --> F[Filesystem / journal / metadata]
  F --> B[Block layer and storage driver]
  B --> C[eMMC controller / FTL]
  C --> N[NAND physical pages and erase blocks]
  C --> E[ECC / bad-block management]
  N --> H[Wear and retention behavior]
  H --> M[Health and service evidence]
~~~
일반 개념도이며 실제 Tesla firmware, storage partitions 또는 내부 주소가 아니다.

## 4. Erase-before-write, FTL, wear leveling
NAND에서는 일반적으로 page 단위 program과 block 단위 erase가 구별된다. FTL(Flash Translation Layer)은 host logical blocks와 physical storage 사이의 mapping을 관리한다. Garbage collection, wear leveling, ECC, bad-block retirement 및 reserve capacity는 storage behavior를 결정할 수 있다. Host가 덮어쓴 논리 데이터의 크기와 실제 NAND에서 program되는 bytes가 다를 수 있다.

| 개념 | 중요 지표 | 해석의 함정 |
| --- | --- | --- |
| P/E cycles | block erase/program wear | host file write 횟수와 같지 않음 |
| Host writes | host-side bytes | NAND physical writes와 다름 |
| WAF | physical writes / host writes | workload 및 controller에 의존 |
| Wear leveling | wear distribution | 균등 마모 보장 아님 |
| ECC | correction capability / error statistics | correctable errors와 data loss는 구분 |
| Retention | time/temperature-dependent validity | 높은 P/E와 장기간 보존의 상호 영향 |
| Bad blocks / reserve | remaining replacement capability | nominal user capacity와 다름 |

## 5. Write amplification과 lifetime의 가상 산술
이상화된 uniform wear model:
Host write budget ≈ C_nominal×N_PE×f_effective/WAF.
Lifetime years≈host budget/(daily host writes×365.25).

8GB/64GB, 3000 P/E, effective fraction 0.8, 가상 daily 2/8/20GB, WAF 1.5/3을 적용했다. 3,000회는 recall report의 **8GB 부품에 대한 기록**이다. 64GB 부품에도 동일 P/E를 적용한 것은 비교를 위한 임의 가정이며 Micron의 실제 정격으로 인용하지 않는다. f=0.8과 WAF도 모두 가정이다. 실제 product lifetime, 보증기간, 서비스 일정으로 사용하지 않는다.

| Nominal GB | Host GB/day | WAF | Ideal host budget GB | Ideal years |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 2 | 1.5 | 12,800 | 17.52 |
| 8 | 2 | 3 | 6,400 | 8.76 |
| 8 | 8 | 1.5 | 12,800 | 4.38 |
| 8 | 8 | 3 | 6,400 | 2.19 |
| 8 | 20 | 1.5 | 12,800 | 1.75 |
| 8 | 20 | 3 | 6,400 | 0.88 |
| 64 | 2 | 1.5 | 102,400 | 140.18 |
| 64 | 2 | 3 | 51,200 | 70.09 |
| 64 | 8 | 1.5 | 102,400 | 35.04 |
| 64 | 8 | 3 | 51,200 | 17.52 |
| 64 | 20 | 1.5 | 102,400 | 14.02 |
| 64 | 20 | 3 | 51,200 | 7.01 |

~~~mermaid
xychart-beta
  title "Hypothetical write budget at 8 GB/day"
  x-axis ["8GB WAF1.5","8GB WAF3","64GB WAF1.5","64GB WAF3"]
  y-axis "ideal years" 0 --> 36
  bar [4.381,2.190,35.044,17.522]
~~~
64GB capacity로 바뀌고 나머지 조건이 모두 같다면 단순 모델의 host write budget은 8배이다. 실제 wear distribution, NAND type, WAF, aging, controller, retention, software workload가 다를 수 있으므로 recall 부품 수명을 8배로 보장하지 않는다.

## 6. 소프트웨어와 물리 마모의 공동 설계
Logging, caching, database journaling, file-system metadata, update and diagnostic records 등은 host writes에 기여할 수 있다. 특정 logging service가 실제 Tesla recall의 유일한 원인이었다는 공식 근거를 이 문서에서 확인하지 않았다. 일반적인 lifecycle validation은 제품에서 실제 필요한 기록과 durable state를 구분하고, host writes와 wear counters를 representative workload에서 측정한다.

| Engineering question | 필요한 evidence |
| --- | --- |
| 어떤 workload가 write demand를 구성하는가 | authorized versioned write accounting |
| Host/NAND 차이는 어느 정도인가 | supplier/controller-level measurement |
| Wear distribution은 균등한가 | qualified device-health evidence |
| 전원/온도 변화에서 data integrity가 유지되는가 | approved physical qualification |
| 수명이 종료되는 경우 기능이 어떻게 유지되는가 | independently reviewed system requirements |

실제 차량 저장장치에 쓰기 workload를 가하거나 재설정하는 코드는 제공하지 않는다. 합성 모델만 실행하였다.

## 7. 파일시스템과 기능 안전의 coupling
리콜 보고서는 마모가 중앙 화면의 software 기능 이상에 연결될 수 있으며 후방카메라 표시, 시야 확보를 위한 설정 및 외부 조명 관련 기능에 영향을 줄 수 있다고 설명한다. 장치의 wear-out 자체와 system-level consequence 사이의 chain을 확인하는 것이 핵심이다. 안전 관련 기능이 장기간 사용되는 storage의 availability에 의존하는 경우 degradation detection 및 approved fallback/continuity evidence를 제품 요구로 관리해야 한다.

~~~mermaid
flowchart LR
  W[Accumulated storage wear] --> I[Data integrity / availability]
  I --> S[Application availability]
  S --> H[Vehicle-level displayed or supported functions]
  E[Independent system safety review] -.-> H
  M[Health and service evidence] -.-> W
~~~

## 8. 개선 조치의 두 계층
공식 report는 2020년에 여러 OTA firmware를 배포하여 영향 가능 기능의 연속성과 wear notification을 보완했고, 해당 8GB daughterboard를 개선된 64GB eMMC 기반 daughterboard로 교체한다고 설명했다. 소프트웨어 완화와 하드웨어 교체를 별개 조치로 기록한다. 당시 특정 update adoption 수치를 현재 fleet에 적용하지 않는다. 실제 서비스는 공식 안내를 따른다.

## 9. Root Cause Analysis의 증거 흐름
Field complaints → configuration and population identification → returned unit and physical evidence → failure mechanism → software and hardware remedy → independent regression and quality review.
부품 수명 종료가 예측 가능하더라도 시스템 설계에서 요구된 lifetime과 사용자의 안전 관련 기능이 만족되는지는 별도의 engineering decision이다. 제품의 예상 mission profile, workload percentile, environmental variation, spare capacity, maintenance policy 및 failure consequence를 통합해야 한다.

## 10. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| NAND-01 | Component identity | approved datasheet and configuration | NOT RUN |
| NAND-02 | Mission-profile writes | representative authorized host-write accounting | NOT RUN |
| NAND-03 | Write amplification | independently defined host/physical boundary | NOT RUN |
| NAND-04 | Endurance | qualified supplier and bench data | NOT RUN |
| NAND-05 | Retention/environment | approved temperature and aging qualification | NOT RUN |
| NAND-06 | Filesystem integrity | independent golden records and recovery evidence | NOT RUN |
| NAND-07 | Health indication | calibrated degradation and service evidence | NOT RUN |
| NAND-08 | System function continuity | approved HIL and vehicle-level review | NOT RUN |
| NAND-09 | Hardware/software change | paired versioned regression | NOT RUN |
| NAND-10 | Field quality | population, failures, corrective action trace | NOT RUN |

## 11. 출처
- [NHTSA Part 573 Safety Recall Report 21V-035, submitted 2021-01-29](https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V035-4682.PDF), pp.1–4; pp.1,2,4 페이지 이미지 확인.
- [Tesla 8GB eMMC Recall FAQ](https://www.tesla.com/support/8gb-emmc-recall-frequently-asked-questions).
- [기존 Tesla infotainment thermal RCA](../기기와모빌리티_devices-mobility/테슬라인포테인먼트와CPU과열RCA_tesla-cockpit-rca2026.md), 별도 22V-296 사례.

**리더 검토:** storage 부품의 초기 기능 PASS와 수명 기간의 제품 안정성은 다르다. firmware workload, physical degradation, monitoring, function continuity, serviceability를 연결해야 한다.
