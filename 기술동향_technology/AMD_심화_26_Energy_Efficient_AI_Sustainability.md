# AMD 기술 혁신 26 — AI의 에너지 한계를 넘어서는 랙 단위 공동 설계와 지속가능한 컴퓨팅
> 조사일 2026-12-29. AMD의 에너지 효율 발표, 공식 방법론 설명 및 IEA의 독립적인 전력 수요 전망을 기반으로 한 엔지니어링 분석. 기업 목표와 달성 실적, 모델 추정, 산업 전체 전망을 분리한다.

## 1. 무엇이 달라졌는가: Chip에서 Node, Rack으로
AI 시대의 전력 문제는 개별 GPU의 TDP만 낮추는 것으로 해결하기 어렵다. 데이터센터에는 CPU, GPU, HBM, network, power conversion, fans/pumps, 냉각, 저장장치와 facility infrastructure가 필요하다. AMD는 2026년 8월 18일, 2024년 대비 2030년 AI 학습·추론용 랙 단위 에너지 효율 20배 목표에 대한 진행 상황으로 2026년 약 4배 향상을 추정한다고 밝혔다.[1,2]
과거 30x25 목표에서는 2020~2025년 AI/HPC node 효율을 30배 개선하는 목표를 제시했고, AMD는 MI355X와 5세대 EPYC 구성에서 기준 시스템 대비 38배에 도달했다고 보고했다.[2] 노드와 랙의 측정 경계·기준연도·workload가 다르므로 38과 20을 곱하거나 직접 비교하지 않는다.

| 구분 | AMD 공개 수치 | 성격 |
|---|---:|---|
| 30x25 | 38배, 2020→2025 | 회사가 보고한 대표 node efficiency 개선 |
| 2026 진행 상황 | 약 4배, 2024→2026 | 측정 데이터와 일부 modeled estimate의 조합 |
| 20x30 | 20배, 2024→2030 | 랙 단위 미래 기술 목표 |
| SW/model multiplier | 추가 개선 가능성 | 미래 알고리즘·생태계 발전에 의존 |

기업의 효율 목표는 향후 세계 전력 사용량 감소의 확정적 근거가 아니다. 특히 2030년 모델에 기반한 rack count 및 carbon intensity 전망은 특정 대표 workload, 미래 제품 구성 및 이용률의 가정이다. 현재 실측으로 표현하지 않는다.[1–3]

## 2. 에너지와 전력, 처리량을 구분한다
전력(W)은 시간당 에너지 전달률이다. 전력 × 시간은 에너지(J 또는 Wh)다. 성능/W은 지속적으로 수행하는 계산량에 대한 효율을, J/operation 또는 J/token은 유효 작업 단위당 에너지 비용을 나타낸다.
예를 들어 동일한 결과를 출력하는 두 시스템이 각각 100 W에서 10초와 160 W에서 4초 동안 동작한다면 소비 에너지는 1000 J와 640 J이다. 순간 전력이 큰 시스템이 작업 단위당 에너지 사용을 줄일 수 있다. 실제 AI 서비스에서는 idle 상태와 서버의 배치, 전력 변환, 냉각, 재시도 및 작업 품질을 포함해야 한다.

~~~mermaid
flowchart TD
 G["Electricity / grid"] --> P["Facility: power conversion and cooling"]
 P --> R["Rack IT power"]
 R --> C["CPU / GPU compute"]
 R --> M["HBM / DDR / caches"]
 R --> N["Network and storage"]
 C --> W["Useful completed workload"]
 M --> W
 N --> W
 P --> H["Heat and environmental footprint"]
~~~

어떤 장치가 peak FLOPS/W에서 우수하더라도 실제 서비스에서 GPU가 idle이거나 응답을 재생성한다면 energy per useful task는 악화될 수 있다. 품질, latency 및 동일한 모델 조건을 유지해야 효율 수치가 의미 있다.

## 3. 에너지 효율을 높이는 물리·아키텍처적 원리
### 3.1 공정, 전압과 switching
일반적인 CMOS dynamic power 근사는 P≈αCV²f이다. 스위칭 activity α, effective capacitance C, voltage V, frequency f가 영향을 준다. 더 작은 capacitance 및 적절한 voltage/frequency 제어로 연산 에너지를 줄일 수 있지만 leakage, reliability, timing margin, 온도, 실제 workload가 함께 작용한다. 공정 노드 숫자가 작아진다고 정확히 비례하는 전력 절감이 보장되지는 않는다.
Chiplet 구조는 서로 다른 기능에 적합한 공정과 규모를 선택할 수 있는 가능성을 제공한다. 그러나 die 간 이동, 패키징, interconnect power, yield 및 제조 자원 등의 비용도 고려해야 한다.

### 3.2 데이터 이동의 비용
Matrix multiplication의 유효 성능은 memory에서 weight와 activation을 얼마나 효율적으로 공급하는가에 좌우된다. 데이터 재사용이 부족하면 연산기보다 memory traffic이 에너지를 소비하는 병목이 될 수 있다. HBM, 큰 cache, locality-aware scheduler, tiling, kernel fusion 및 통신 중복 감소가 중요해진다.
HBM bandwidth를 높이는 것은 그 자체로 무조건 에너지 절감을 의미하지 않는다. 더 높은 bandwidth로 더 많은 데이터를 실제로 이동시킬 경우 소비 전력이 늘 수 있다. 중요한 것은 하나의 유효한 계산에 필요한 이동량과 joules/byte를 함께 줄이는 것이다.

### 3.3 저정밀도와 모델 구조
FP8·MXFP4, quantization 및 sparsity는 모델 weight·activation의 이동량을 줄이고 일부 workload에서 연산을 더 효율화할 수 있다. 더 낮은 precision으로 품질이 떨어지거나 추가 추론·재시도가 필요하면 전체 효율 이득이 상쇄될 수 있다. MoE는 token별 일부 계산을 줄일 수 있지만 전체 weight 저장과 expert communication 비용이 존재한다.
서빙 시스템은 작은 모델로 해결 가능한 작업을 큰 모델에 무조건 전달하지 않고 적합한 모델과 연산 경로를 선택할 수 있다. 비용 절감과 정확도의 균형, model routing 오류, 요청의 민감도와 latency 요구가 설계의 핵심이다.

### 3.4 Scale-up, scale-out 및 전체 시스템 이용률
가속기가 데이터를 기다리는 시간에도 일정한 전력을 사용한다. 여러 GPU 사이의 collective, CPU orchestration, storage read 및 network queue가 GPU의 실제 이용률을 떨어뜨릴 수 있다. 병목을 줄이고 올바른 workload를 배치하면 같은 시스템 전력에서 더 많은 유효한 작업을 완료할 가능성이 있다.
가정 1개 GPU가 단독으로 100단위/s를 수행하고 전력 200 W를 쓰며 8개를 연결해 70% scaling efficiency만 얻는다면 compute throughput은 560단위/s다. GPU 전력만 단순 합산하면 1600 W이고 전체 network/CPU/cooling은 제외된다. 유효 작업당 GPU 에너지는 단독 2 J/단위에서 약2.86 J/단위로 증가한다. 더 큰 GPU 수 자체가 높은 에너지 효율을 보장하지 않는 산술 예시다.

## 4. 냉각과 전력 인프라가 반도체 성능을 제한한다
고밀도 랙에서 발생하는 열은 semiconductor junction에서 package, heatsink/cold plate, coolant loop, facility로 이동해야 한다. Liquid cooling은 높은 열 밀도에 대응하는 방법 중 하나이며 팬 및 공기 흐름의 제약을 줄일 수 있다. 그러나 펌프 전력, coolant distribution, 열교환기, 누수 위험, 유지보수, 냉각수 관리 및 지역적 물 자원 부담을 검토해야 한다.
효율적인 랙이 같은 수의 작업을 수행하는 데 에너지를 덜 쓰더라도 랙당 peak power는 오히려 증가할 수 있다. Power delivery network, power supply, transformer, backup power, grid connection 및 demand management가 병목이 될 수 있다. 단일 chip의 power limit와 시설의 수용 전력을 구분한다.

### 4.1 PUE와 전체 에너지
PUE(Power Usage Effectiveness)는 전체 facility energy를 IT equipment energy로 나눈 비율이다. 가정 IT energy 1 MWh에서 PUE가 1.4라면 facility는 1.4 MWh, PUE 1.2라면 1.2 MWh를 소비한다. 같은 IT 작업이라는 전제에서 약14.3%의 facility energy 감소다.
PUE는 장비가 수행하는 실제 유효 작업량이나 전력원의 탄소 집약도, 냉각수 사용량, 장비 제조 과정의 영향을 설명하지 않는다. 높은 수준의 효율 지표 하나만으로 데이터센터 전체의 지속가능성을 단정하면 안 된다.

## 5. IEA 전망으로 보는 사회 전체의 전력 문제
IEA의 2025년 Energy and AI 보고서는 2024년 세계 데이터센터 전력 소비를 약 415 TWh로 추정하고 2030년 약 945 TWh에 도달하는 기준 시나리오를 제시했다.[4] 2026년 12월에 확인한 후속 Key Questions on Energy and AI 요약은 2025년 약 485 TWh에서 2030년 약 950 TWh로 증가하는 중심 전망을 제시한다.[5] 이는 AMD 제품만이 아니라 데이터센터 전체의 전력 소비 전망이며, 미래 실제 소비량으로 확정된 값이 아니다.

| 기준 | 데이터센터 전력 소비 | 분류 |
|---|---:|---|
| 2024 | 약 415 TWh | 2025 IEA 보고서의 추정 |
| 2025 | 약 485 TWh | 후속 IEA 보고서의 추정 |
| 2030 | 약 945 TWh | 2025 보고서의 중심 전망 |
| 2030 | 약 950 TWh | 후속 보고서의 중심 전망 |

지역적 문제도 중요하다. 데이터센터는 특정 지역에 집중되어 전력망의 접속 용량과 냉각, 지역 주민의 비용 및 물 자원에 영향을 줄 수 있다. 세계 전체 전력 수요에서 차지하는 비율이 작더라도 개별 도시의 영향은 클 수 있다.

## 6. 효율 향상이 전력 소비 감소를 보장하지 않는 이유
전체 에너지 사용량은 대략 작업량×작업당 에너지로 이해할 수 있다. 동일한 품질과 작업 범위에서 효율이 20배 개선되어 작업당 에너지가 1/20로 감소하더라도 작업 수가 40배로 증가하면 전체 에너지는 2배가 된다. 이 예시는 rebound effect를 설명하기 위한 것이며 AMD의 2030년 결과를 예측한 것이 아니다.
저렴한 AI가 더 많은 과학 연구와 교육, 자동화 서비스를 가능하게 하는 것은 긍정적인 잠재력이다. 하지만 계산 수요가 무한히 증가하거나 가치가 낮은 작업이 급증하면 전력·탄소·자원 부담이 커질 수 있다. 에너지 효율과 수요 관리, 실제 사회적 효용을 같이 고려해야 한다.

## 7. 산업 가치: 무엇을 비교해야 하는가
| 관점 | 경제적·기술적 의미 |
|---|---|
| 데이터센터 | 같은 facility 전력으로 더 많은 유효 작업, 전력 접속 제약 완화 가능성 |
| 연구기관 | 계산 비용과 대기 시간 감소, 더 큰 연구 수행 가능성 |
| AI 서비스 | 품질과 응답 시간에 맞는 더 낮은 inference cost |
| 전력·냉각 산업 | 고효율 변환, 열교환, 전력망 관리 기술의 중요성 |
| 제조업 | 에너지와 자원의 lifecycle 관리, repair와 장기 운용 |
| 사회 | 전력 비용 및 환경 부담 완화 가능성, 접근성의 확대 |

Total cost of ownership(TCO)은 chip 가격뿐 아니라 facility, 전력, 냉각, 운영 인력, software migration, 장애와 장비 수명 등을 포함해야 한다. 투자 회수는 workload와 실제 이용률에 의존한다. 성능/W의 높은 peak를 기준으로 TCO 우위를 확정할 수 없다.

## 8. 탄소, 물 및 장비 lifecycle
운영 탄소 배출은 사용한 전력량과 전력원의 배출 집약도에 영향을 받는다. 가정 100 MWh와 0.4 kgCO2e/kWh라면 40 tCO2e의 전력 관련 산술이 된다. 지역과 시간에 따른 실제 전력 mix, 계약 방식 및 carbon accounting 범위를 확인해야 한다. 재생에너지 구매 계약만으로 모든 시점의 실제 전력 공급이 무탄소라는 뜻은 아니다.
반도체 제조, HBM 및 package 생산, 물·화학물질·소재 사용, 운송, 수리 및 폐기도 사회적 비용이다. 새 hardware의 운영 효율이 높더라도 기존 장비를 지나치게 빨리 교체하면 embodied impact가 커질 수 있다. 장비의 적절한 수명, 재배치, 수리·재사용 및 재활용을 함께 보아야 한다.[3,6]
효율과 환경적 이득의 지표는 서로 다르다. PUE, water usage, grid carbon intensity, lifecycle emissions, useful work per energy, availability 및 quality를 구별하여 해석하는 것이 필요하다.

## 9. 인류에게 중요한 이유
AI가 과학·의료·교육·산업에 더 깊이 활용될수록 계산 자원은 지식과 생산성의 기반이 된다. 동일한 에너지로 더 많은 유용한 작업을 가능하게 만드는 혁신은 전력 제약이 있는 연구실과 국가, 작은 기업에 새로운 기회를 줄 수 있다. 특히 기후 예측, 신소재 및 신약 연구 같은 분야에서 필요한 계산 비용을 낮출 가능성이 있다.
반면 효율의 이득이 특정 대형 기업의 계산량 확대에만 사용된다면 지역 전력 부담이나 계산 자원의 불균형이 해소되지 않을 수 있다. 사회적 관점에서 효율 향상을 공개적으로 측정하고 전력망·지역 환경과 조화롭게 인프라를 확장하며, 실제 유용한 연구와 서비스에 접근할 수 있게 하는 제도가 필요하다.

## 10. 엔지니어링 리더 관점의 결론
AMD의 20x30 목표가 중요한 이유는 AI의 성능 경쟁을 반도체 하나의 연산율에서 전체 컴퓨팅 시스템의 효율 문제로 확장하기 때문이다. 목표가 달성되더라도 세계의 전력 소비가 자동으로 감소하지는 않는다. 앞으로 가장 가치 있는 혁신은 정확성과 응답성을 유지하면서 유효 작업당 에너지와 비용을 줄이고, 실제 과학적·산업적·사회적 결과로 이어지는 컴퓨팅을 제공하는 것이다. 이를 평가하려면 회사의 목표 및 가정과 실제 제품·시설의 장기 운영 데이터를 구분해야 한다.

## 공개 자료
1. [AMD — Rack-scale AI energy-efficiency goal progress, 2026-08-18](https://newsroom.amd.com/news/amd-tracks-ahead-of-rack-scale-ai-energy-efficiency-goal/)
2. [AMD — Data Center Sustainability, 30x25 및 20x30](https://www.amd.com/en/corporate/corporate-responsibility/data-center-sustainability.html)
3. [AMD Corporate Responsibility — goals and methodology caveats](https://www.amd.com/en/corporate/corporate-responsibility.html)
4. [IEA — Energy and AI, 2025 executive summary](https://www.iea.org/reports/energy-and-ai/executive-summary)
5. [IEA — Key Questions on Energy and AI, 후속 전망](https://www.iea.org/reports/key-questions-on-energy-and-ai/executive-summary)
6. [AMD — Scaling Impact, 2025–26 Corporate Responsibility Report summary](https://newsroom.amd.com/news/scaling-impact-2025-26-corporate-responsibility-report/)
