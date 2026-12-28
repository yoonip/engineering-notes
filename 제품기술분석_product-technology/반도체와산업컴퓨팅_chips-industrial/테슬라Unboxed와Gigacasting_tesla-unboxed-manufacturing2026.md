# Tesla Unboxed Process · Gigacasting — Cybercab 모듈 생산과 제조 검증

**기준일: 2026-12-28 KST.** 공개자료 기반 독립 엔지니어링 설계 검토. Tesla 내부 설계·실제 실험·제품 적합 판정이 아니다. 제조사 사양, 특허, 논문, 공개 보도와 교육용 계산을 구분한다. [독립 공통 실험 소스](../tesla-extended-technology-lab.js) · [실행 결과 JSON](../tesla-extended-technology-lab-results.json). 제품 시험은 NOT RUN. 실제 고전압·냉매·충전·계통·생산 설비 조작을 수행하지 않았다.

## 1. 공개 이벤트와 제조 전략
2026-09-08 Tesla Robotaxi 계정은 Cybercab의 병렬 모듈 조립과 최종 결합을 소개했다. 9월 9일 InsideEVs·MarkLines 등은 공개 영상 내용을 보도했다. Tesla는 조립라인 규모를 절반으로 줄이는 효과를 주장했고 CEO는 기존 방식 대비 5배 이상 빠른 생산이라는 표현을 사용했다. 실제 비교 기준(생산 takt, lead time, labor hours, factory footprint), 안정화된 수율, 양품 수 및 공정별 측정 원시값은 공개되지 않았다. 기사에 포함된 영상 설명을 읽었으며 전체 현장 영상을 독립적으로 계측하거나 생산라인을 방문하지 않았다.

2025-01-29 SEC에 제출된 Tesla 2024 Q4 자료는 Cybertruck의 front/rear 구조 대형 주조에 9,000-ton press와 custom alloy를 사용한다고 보고했다. 같은 기술이 모든 모델에서 같은 press capacity·합금·부품 수로 사용된다는 뜻이 아니다. press의 clamping force는 생산부품의 무게나 공장 생산량이 아니다.

## 2. 전통적인 직렬 생산과 병렬 모듈 생산
~~~mermaid
flowchart LR
  A[Body / module A] --> B[Station B]
  B --> C[Station C]
  C --> D[Final integration and EOL]
~~~

~~~mermaid
flowchart LR
  F[Front module] --> J[Final joining]
  M[Middle / battery-related module] --> J
  R[Rear module] --> J
  J --> E[EOL and independent checks]
~~~
두 관계도는 제조 방식의 일반 모델이다. 실제 Tesla 생산라인 세부 배치, 작업순서, 장비 위치 및 cycle time은 확인되지 않았다.

병렬화는 여러 모듈의 작업을 겹쳐 unit lead time을 줄이고 작업 접근성을 개선할 가능성이 있다. 그러나 정상상태 throughput은 가장 느린 station, 병목 장비, 결합 작업, buffer, 공급 제약 및 품질에 제한된다. 직렬 assembly line도 여러 unit을 동시에 pipeline으로 처리한다. 따라서 serial 작업시간의 단순 합과 parallel max의 비율을 그대로 실제 생산량 증가율로 주장하면 안 된다.

## 3. Takt time, cycle time, lead time
- Takt time = available production time / customer demand.
- Station cycle time: 특정 작업의 반복 간격.
- Unit lead time: 개별 unit이 release부터 completion까지 소요한 시간.
- Throughput: 시간당 완료 양품 수(분모 및 rework 정의 필요).
- WIP: 작업 중 물량. 안정적인 조건에서 Little's Law, WIP≈throughput×average flow time.

가상 8시간에서 480개를 요구하면 takt 60초이다. 단일 critical station 75초라면 그 station의 이상적 처리 능력은 시간당 48개로 목표 60개/h보다 낮다. 설비 추가, 공정 재배치, cycle 개선 등이 일반적인 의사결정이지만 제품·설비의 안전과 품질 요구가 선행되어야 한다.

## 4. 실행한 독립 생산 모델
100개 unit을 50초 간격으로 release. 가상의 작업시간 60/45/50/40초. 직렬은 4개 station의 pipeline, 병렬은 처음 3개 모듈 별 station 후 join, 별도 경우 join 75초. 무한 buffer, no failures/rework, deterministic release 가정. 실제 공장 또는 Cybercab 생산율이 아니다.

| Mode | Units | 첫 unit 완료 s | 최종 완료 s | P95 unit lead s | 마지막 20 unit 평균 간격 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| serial | 100 | 195 | 6135 | 1135 | 60 |
| parallel | 100 | 100 | 6040 | 1040 | 60 |
| parallel_slow_join | 100 | 135 | 7560 | 2485 | 75 |

~~~mermaid
xychart-beta
  title "Synthetic assembly: first-unit time and steady interval"
  x-axis ["Serial","Parallel","Slow join"]
  y-axis "seconds" 0 --> 200
  bar [195,100,135]
  bar [60,60,75]
~~~

두 series는 첫 unit 완료와 정상상태 근사 interval이다. 병렬화는 첫 unit을 195→100초에 완료하지만 정상상태 60초/unit은 동일하다. join이 75초면 병목이 되어 정상상태 처리 간격이 75초로 증가한다. 이 결과는 생산속도 주장을 검토할 때 반드시 정의를 확인해야 한다는 독립 반례다.

## 5. Gigacasting의 기계·공정적 의미
일반적인 high-pressure die casting은 용융 금속을 금형에 충전하여 복잡한 부품을 생산한다. 대형화는 여러 개의 stamping/welded part를 단일 구조로 통합할 가능성이 있다. 실제 Tesla의 금형·주조 alloy composition·공정 recipe·수율을 확보한 것은 아니다.

| 기대 이점 | 기술적 제약 |
| --- | --- |
| 부품 수와 접합부 감소 | 큰 금형, 장비 및 공정 투자 |
| 공차 연결부 감소 가능 | 주조 수축, 변형 및 국부 치수 문제 |
| 조립시간 단축 가능 | 공정 안정화와 불량 단위의 비용 |
| 재료/공정 통합 | alloy properties와 repairability |
| 모듈화 | 결합부 precision, independent quality handoff |

공정의 성공은 부품 수 감소가 아니라 조립 후 structural performance, mass, dimensional quality, fatigue, crash qualification, service repair, 전체 good-unit cost의 동시 달성 여부로 평가한다. 용융금속 취급 및 대형 설비 조작 절차는 범위에서 제외한다.

## 6. Dimensional engineering와 tolerance stack
일반적으로 최종 위치 오차가 여러 독립 공차의 합으로 나타날 수 있다. worst-case bound는 ∑|δ_i|, 독립 centered random variable이면 표준편차 RSS=sqrt(∑σ_i²)로 근사한다. 예를 들어 세 독립 기여 0.2/0.3/0.4mm를 표준편차로 가정하면 RSS≈0.539mm, 절대 공차 bound를 각각 0.2/0.3/0.4mm로 정의한 경우 worst-case 합 0.9mm. 표준편차와 hard tolerance는 같은 정의가 아니므로 직접 동일 기준으로 사용하지 않는다.

중요한 것은 모듈 좌표계와 reference datum, fixture의 반복성, 결합부 측정 위치, thermal expansion 및 calibration의 일관성이다. 공차 분포에 상관성이나 bias가 있으면 RSS 단순 가정은 깨질 수 있다.

## 7. 공정 품질·계측·Traceability
~~~mermaid
flowchart TD
  M[Material and lot identity] --> C[Module process]
  C --> I[Independent dimensional and functional inspection]
  I --> J[Final integration]
  J --> E[End-of-line verification]
  E --> G[Serialized evidence and disposition]
  G --> R[Field quality feedback]
  R --> C
~~~

| 증거 | 요구되는 내용 |
| --- | --- |
| Incoming | lot identification, material certification |
| In-process | calibrated measurements, fixture and tool state |
| Integration | module version, mating dimensions, interfaces |
| EOL | approved checks, test coverage and raw evidence |
| Rework | repair disposition and repeat verification |
| Field | unit identity, production history, incident review |

Cp=(USL−LSL)/(6σ), Cpk=min((USL−μ)/(3σ),(μ−LSL)/(3σ))는 공정 분포가 안정적이라는 조건에서 사용하는 일반 지표다. Cp/Cpk가 높다고 전체 품질이나 field reliability가 자동 보장되지 않는다. 실제 Tesla의 공정 capability 자료는 미공개이다.

## 8. 비용과 생산 확장의 engineering gate
설치 capacity → nominal cycle → available time → performance loss → quality loss → shipped conforming units. 기존 [배터리 제조 보고서](../기기와모빌리티_devices-mobility/테슬라4680과배터리제조_tesla-battery-manufacturing2026.md)의 OEE 실험과 연결한다. 공장 면적 감소는 생산능력, 운송, maintenance access, inventory 및 안전구역을 함께 고려한다. 초기 ramp의 순간 output과 안정화된 양산의 evidence를 구분한다.

## 9. DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| MFG-01 | Module interface | approved datum and compatibility requirements | NOT RUN |
| MFG-02 | Dimensional capability | calibrated distributions and gauge study | NOT RUN |
| MFG-03 | Casting quality | approved material and inspection evidence | NOT RUN |
| MFG-04 | Structural qualification | independent applicable test report | NOT RUN |
| MFG-05 | Station timing | actual defined cycle/lead/takt data | NOT RUN |
| MFG-06 | Join bottleneck | WIP, queues and good-unit throughput | NOT RUN |
| MFG-07 | Traceability | serialized process and module manifests | NOT RUN |
| MFG-08 | EOL coverage | approved independent quality checks | NOT RUN |
| MFG-09 | Rework and yield | denominator and disposition evidence | NOT RUN |
| MFG-10 | Ramp and field quality | stable process and incident review | NOT RUN |

## 10. 출처
- [InsideEVs, 2026-09-09: Cybercab Unboxed manufacturing](https://insideevs.com/news/807603/tesla-cybercab-unboxed-production-video/), Tesla 공개 영상에 대한 보도.
- [MarkLines, 2026-09-09: Unboxed assembly](https://www.marklines.com/en/news/350609), 공개 요약 범위.
- [Benzinga, 2026-09-09: CEO의 5배 주장](https://www.benzinga.com/markets/tech/26/09/61676810/elon-musk-says-teslas-cybercab-production-is-over-5-times-faster-hopes-for-europe-launch-soon).
- [Tesla Q4 2024 update SEC exhibit, slide 15](https://www.sec.gov/Archives/edgar/data/1318605/000162828025002993/exhibit991.htm).
- [Tesla Q3 2026 Form 10-Q](https://www.sec.gov/Archives/edgar/data/1318605/000162828026066775/tsla-20260930.htm), 생산능력 확장 관련 회사 설명.
