# Tesla 리튬 정제 · 배터리 소재 · 폐배터리 재활용 — Circular Materials Engineering

**2026-12-28 KST · 공개 근거 기반 독립 설계 검토.** Tesla 내부 문서나 직원의 실제 의견, 실물 제품 적합 판정이 아니다. 공식 발표/시험/규제 기록과 독립 연구, 일반 공학 이론 및 가상 모델을 구분한다. [공통 실험 소스](../tesla-deep-systems-lab.js) · [실행 결과 JSON](../tesla-deep-systems-lab-results.json). 제품 DVP는 NOT RUN이며 실제 Tesla 차량·설비에 접속하거나 물리적인 시험을 수행하지 않았다.

## 1. 최신 확인한 Tesla의 공개 현황
Tesla의 2026-08-13 공식 글은 battery manufacturing scrap와 end-of-life battery의 회수, mechanical processing, intermediate materials 생산 및 새 배터리 재투입이라는 순환 방향을 설명한다. 회사는 미국 재활용 운영에서 주요 소재 회수율 90% 초과, Nevada 시설의 2025년 처리량 약 3,000 metric tons, Texas 시설의 2026년 말 제조 scrap 연간 3,000t 처리 목표를 공개했다. 90%의 정확한 물질별 분모·평균 방식·독립 mass balance를 확인하지 못했다. 처리한 총 물질 무게는 순수 lithium recovered mass가 아니다. 연말 목표가 달성됐는지 별도 실적을 확보하지 못했다.

Tesla의 2026-01-28 공개 Q4 2025 자료는 Gulf Coast lithium refinery pilot production과 spodumene에서 lithium hydroxide로 이어지는 개발을 설명했다. Q3 2026 update는 Texas cathode material과 lithium refining 등 공급망 확대를 계속 보고했다. 이 정보는 실제 refining recipe, 순도, 수율, 연간 production, 원료 종류 전체 또는 비용을 공개한 자료가 아니다.

## 2. Upstream → cell → downstream
~~~mermaid
flowchart LR
  M[Primary mineral / recovered feed] --> R[Refining and material qualification]
  R --> C[Cell material and cell production]
  C --> P[Pack and product lifecycle]
  C --> S[Manufacturing scrap]
  P --> E[End-of-life collection]
  S --> B[Mechanical preprocessing]
  E --> B
  B --> I[Intermediate material recovery]
  I --> R
~~~
개념적인 material flow다. 실제 Tesla chemical process recipe 또는 시설의 내부 설계가 아니다. Upstream material 공급 안정성, material specifications, product engineering 및 downstream recycling이 공동 최적화 문제로 연결된다.

## 3. Spodumene, lithium hydroxide와 질량의 정의
spodumene은 lithium-bearing mineral이고 lithium hydroxide는 여러 배터리 소재 생산에 사용할 수 있는 정제된 화합물이다. ore/concentrate의 무게, 순수 lithium 원소 질량, lithium hydroxide compound mass, lithium carbonate equivalent(LCE)는 서로 다른 양이다. 수분·불순물·염·원소 조성 및 배합 경계를 구분한다.
공개된 Tesla 공정의 반응 조건·시약·온도·설비 설정을 복원하지 않는다. 정제나 폐배터리 물리·화학 처리는 산업 전문 시설과 안전·환경 허가의 범위다.

## 4. 배터리 recycling 방식의 일반적 비교
| 접근 | 일반 원리 | 비교할 근거 |
| --- | --- | --- |
| Mechanical preprocessing | 분리 및 농축된 intermediate 생산 | target-element mass balance, contamination |
| Pyrometallurgical | 고온 처리로 금속 성분 회수 | energy, emissions, target materials |
| Hydrometallurgical | 용액 기반 분리·정제 | water/reagent use, recovered purity |
| Direct recycling | active material 기능/구조의 보존 및 회복 지향 | feedstock compatibility, qualification |
| Closed-loop integration | 회수 소재를 실제 신규 공급망에 사용 | qualified output, traceability and uptake |

이 분류는 산업 기술 개요이며 Tesla가 모든 방식을 실제 운영한다는 뜻은 아니다. 일반적인 black mass는 여러 electrode materials 및 불순물이 섞인 농축 intermediate로, 곧바로 battery-grade cathode라는 뜻이 아니다.

## 5. 소재별 chemistry가 재활용에 미치는 영향
이전 [4680/LFP/BMS 보고서](테슬라4680과배터리제조_tesla-battery-manufacturing2026.md)는 cell 형상과 chemistry를 구분했다. Nickel-rich chemistry와 LFP에서 유가금속 종류·경제성·material recovery의 제약이 다를 수 있다. Graphite, electrolyte, copper, aluminum, lithium 등은 별도의 mass balance 및 품질 요구를 가진다. 초기 scrap과 오래 사용한 pack은 contamination 및 aging 이력도 다르다. 단일 facility 평균을 모든 chemistry와 모든 소재의 원소별 회수율로 해석하지 않는다.

## 6. 실제 실행: material mass balance
가상의 target element 초기 1,000kg, 수거율 c, 공정 회수율 r, 회수품 qualification yield q=95%. qualified return=1000×c×r×q. not collected, process loss, qualification loss 및 returned mass를 합산해 원래 원소 질량과 일치하는지 검사했다. 1,000kg은 pack 무게가 아니라 한 target element의 가상 무게이다.

| Collection | Process recovery | Qualification | Qualified return kg | Not collected kg | Process loss kg | Quality loss kg | Return % |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 60% | 80% | 95% | 456 | 400 | 120 | 24 | 45.6% |
| 60% | 90% | 95% | 513 | 400 | 60 | 27 | 51.3% |
| 60% | 95% | 95% | 541.5 | 400 | 30 | 28.5 | 54.1% |
| 80% | 80% | 95% | 608 | 200 | 160 | 32 | 60.8% |
| 80% | 90% | 95% | 684 | 200 | 80 | 36 | 68.4% |
| 80% | 95% | 95% | 722 | 200 | 40 | 38 | 72.2% |
| 95% | 80% | 95% | 722 | 50 | 190 | 38 | 72.2% |
| 95% | 90% | 95% | 812.25 | 50 | 95 | 42.75 | 81.2% |
| 95% | 95% | 95% | 857.375 | 50 | 47.5 | 45.125 | 85.7% |

~~~mermaid
xychart-beta
  title "Illustrative qualified return with 80% collection"
  x-axis ["80% recovery","90% recovery","95% recovery"]
  y-axis "kg from 1000 kg target element" 0 --> 1000
  bar [608,684,722]
~~~
수거율 80%, 공정 회수율 90%, qualification 95%라는 조건에서 실제 신규 공급망에 적합한 소재의 모형상 비율은 68.4%이다. **90% 공정 회수율과 90% 전체 closed-loop return은 다르다.** 이 결과는 Tesla의 실제 수거율, 소재 순도 또는 90% 공개 수치의 재현이 아니다.

## 7. 품질과 계측
| Gate | 입력과 출력에서 정의해야 할 것 |
| --- | --- |
| Collection | source lot, mass, chemistry, disposition |
| Preprocessing | target-element inventory, cross-contamination |
| Intermediate | assay, yield, mass balance boundaries |
| Refining | impurity profile, composition, approved qualification |
| Cell production | material compatibility, electrochemical reference |
| Traceability | source/process/test revision and qualified usage |

공정 수율뿐 아니라 소재의 battery-grade qualification이 중요하다. assay의 검출 한계·측정 uncertainty·sample representativeness, mass balance residual을 기록한다. 회사의 recycle claim을 검증하려면 소재별 원소 질량, incoming/outgoing stream, waste treatment 및 외부 공급망으로의 재투입 증거가 필요하다.

## 8. 환경 영향과 에너지
recycling 또는 refining의 environmental benefit은 functional unit, system boundary, energy source, transport, water, reagents, emissions, by-product allocation, virgin-material counterfactual에 따라 달라진다. kg of recovered material과 kg of battery-grade material을 혼동하지 않는다. 실제 제조사의 탄소배출량 또는 원가 절감을 가상 모델에서 산출하지 않는다.

## 9. 개발 리더의 supply-chain gate
원료 공급 확대와 chemical material qualification을 동시에 진행하되 cell engineering과 BMS/thermal/system validation의 영향 범위를 추적해야 한다. 소재 공급자 변경이 cell performance, cycle life, process window, safety qualification에 미치는 영향을 독립 검증한다. 설비 installed capacity와 실제 production, qualified output, scrap recycled, shipped product를 각각 기록한다.

## 10. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| MAT-01 | Material identity | approved composition and lot records | NOT RUN |
| MAT-02 | Collection boundary | traceable incoming mass and chemistry | NOT RUN |
| MAT-03 | Element balance | calibrated mass/assay and uncertainty | NOT RUN |
| MAT-04 | Intermediate quality | approved impurity and yield evidence | NOT RUN |
| MAT-05 | Refining qualification | independent material specifications and output | NOT RUN |
| MAT-06 | Cell compatibility | qualified electrochemical reference testing | NOT RUN |
| MAT-07 | Process consistency | controlled lot-level distributions | NOT RUN |
| MAT-08 | Environmental reporting | verified functional unit and system boundary | NOT RUN |
| MAT-09 | Closed-loop utilization | documented qualified material return | NOT RUN |
| MAT-10 | Change control and safety | independent environmental and product review | NOT RUN |

## 11. 출처
- [Tesla, Closing the Loop and Recovering Material from Our Batteries, 2026-08-13](https://www.tesla.com/learn/closing-loop-and-recovering-material-our-batteries).
- [Tesla Q4 2025 update, SEC exhibit, 2026-01-28](https://www.sec.gov/Archives/edgar/data/1318605/000162828026003837/exhibit991.htm), refinery pilot.
- [Tesla 2026 Q3 10-Q](https://www.sec.gov/Archives/edgar/data/1318605/000162828026066775/tsla-20260930.htm), 공급망 및 제조 투자.
- [Tesla 2025 Impact Report 공식 안내](https://www.tesla.com/impact), 회사 보고 자료.
- [Tesla vehicle batteries engineering, 2026-09-01](https://www.tesla.com/learn/engineering-tesla-vehicle-batteries-safety-durability-longevity).

**검토 결론:** 제조사가 공개한 recovery는 중요한 기술 진전이나, 수거율·공정 수율·순도·실제 신제품 재투입 및 외부 독립 검증이 서로 다른 증거라는 점을 유지한다.
