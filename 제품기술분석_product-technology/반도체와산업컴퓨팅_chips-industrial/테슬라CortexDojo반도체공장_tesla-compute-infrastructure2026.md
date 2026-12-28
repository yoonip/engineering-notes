# Tesla Cortex · Dojo 3 · Terafab · AI Factory — 학습 컴퓨팅과 반도체 제조

**기준일 2026-12-28 KST.** 공개 자료를 바탕으로 한 독립 엔지니어링 리더의 설계 검토. 실제 Tesla 내부 문서·장비 시험·제품 적합 판정이 아니다. 공개 사양, 회사 전망, 독립 보도, 설명용 모델을 구분한다. 관련 [실행 코드](../tesla-systems-engineering-lab.js)와 [실제 실행 결과](../tesla-systems-engineering-lab-results.json)는 공통 실험에 통합했다. 모든 실제 Tesla product test는 NOT RUN이다.

## 1. 기술·일정·증거 구분
| 시스템 | 2026-12-28 확인한 공개 상태 | 미확인 |
| --- | --- | --- |
| Cortex 1 | Q3 2026 >105MW, production | GPU 수/구성, 실효 FLOPS, 이용률 |
| Cortex 2 | Q3 2026 >120MW, production | 세대별 GPU topology, measured throughput |
| 기타 compute | Q3 자료의 별도 40MW (Cortex 1/2에 포함되지 않음) | 실제 전체 연말 수치 |
| 400MW | Q3 자료의 2026년 말 training compute 목표 | 목표 달성 여부 미확인 |
| Dojo 2 | 2025년 8월 기존 프로젝트 종료 관련 CEO 발언 보도 | 전체 IP/팀 이전 상세 |
| Dojo 3 | 2026-01-18 개발 재개 발언, 1/18~19 보도 | 실제 제품화, benchmark, volume |
| Austin fab/Terafab | Q3 자료: Austin fab 공사, 2027 장비 commissioning 계획; 별도 언론 보도 | Terafab 전체 계획·파트너·공정·수율·생산 일정 확정 불가 |

400MW는 training infrastructure의 전력 규모 목표이며 달성된 chip compute performance나 FLOPS가 아니다. Q3 capacity의 >105, >120, 별도 40을 사용하면 공개 표의 최소 합산 규모는 >265MW이다. 회사 도표는 향후 계획을 별도로 표시한다. Dojo 3 재개를 실제 새 시스템 설치/학습 시작으로 바꾸지 않는다.

## 2. 학습과 추론의 요구 차이
| 관점 | Training | On-device inference |
| --- | --- | --- |
| 병렬화 | data/model/pipeline parallel, collective | batch/latency constraints |
| 메모리 | activations, optimizer state, weights, checkpoints | weights, activation/scratch, local bandwidth |
| 통신 | high bandwidth all-reduce and transfers | sensor/ISP, SoC NoC and DMA |
| 전력 | rack and site cooling / availability | vehicle/robot thermal and power envelope |
| 검증 | convergence, reproducibility, checkpoint recovery | golden output, tail latency, correctness |
| 제품 지표 | time-to-quality and useful utilization | latency/power/quality at fixed workload |

## 3. 데이터센터의 계층
~~~mermaid
flowchart TD
  D[Data ingestion and versioned dataset] --> S[Storage and preprocessing]
  S --> H[Host CPU / system memory]
  H --> A[Accelerator and local memory]
  A <--> F[High-speed interconnect / collective fabric]
  F <--> A2[Other accelerator workers]
  A --> C[Model checkpoints and evaluation]
  C --> E[Versioned inference artifact]
  P[Site power cooling telemetry] -.-> A
  P -.-> F
~~~
일반 training system concept. 실제 Tesla network topology, GPU count, interconnect protocol, data center software 미공개이다. 공개 MW를 GPU 수로 환산하는 경우 accelerator nameplate power, CPU/network/cooling, rack power, PUE 및 utilization의 경계가 필요하다. 본문은 이를 확정하지 않는다.

## 4. Parallel training과 collective 비용
일반 synchronous data parallel에서는 각 worker가 gradient를 계산한 뒤 aggregate한다. ring all-reduce의 단순 모델에서 worker당 전송량=2(N−1)/N*S, bandwidth 지배항≈2(N−1)S/(NB), latency 항은 구현별 다르다. 가상 N=8, gradient 4GB, effective link BW 100GB/s라면 worker당 전송량 7GB, 순수 bandwidth 하한 70ms. 실제 Tesla workload나 링크 성능이 아니다.

| 병렬화 | 주된 병목 |
| --- | --- |
| Data parallel | gradient communication and synchronization |
| Tensor parallel | frequent collectives and activation traffic |
| Pipeline parallel | pipeline bubbles and microbatching |
| Expert parallel | dispatch imbalance and all-to-all traffic |
| Checkpoint | storage/network I/O and restart overhead |

Useful accelerator utilization = task에 실제 기여한 compute / available compute time. 단순 GPU busy counter는 통신 대기·재실행·낮은 kernel utilization을 설명하지 못할 수 있다.

## 5. Training power and energy
P=E/t. 가상의 평균 400MW 부하를 24h 유지하면 9.6GWh/일, 365일이면 3.504TWh/년. 이 값은 목표치에 단순 상시 부하를 가정한 계산이며 실제 Tesla 소비량이 아니다. PUE=facility power/IT power. 400MW가 IT load이고 PUE=1.15라고 가정하면 facility 460MW. 반대로 400MW가 facility total이면 IT load는 약 347.8MW이다. Tesla의 공개 MW의 실제 계량 경계를 확인하기 전에는 서로 다른 가정을 혼합하지 않는다.

| 가상 IT load | PUE 1.10 | PUE 1.15 | PUE 1.25 |
| ---: | ---: | ---: | ---: |
| 100 MW | 110 MW | 115 MW | 125 MW |
| 200 MW | 220 MW | 230 MW | 250 MW |
| 400 MW | 440 MW | 460 MW | 500 MW |

열 제거는 power뿐 아니라 coolant, heat exchanger, pump, redundancy, facility ambient에 달려 있다. 단순 water equivalent Qdot=m_dot cp ΔT의 가상 모델에서 1MW 열, cp=4.18kJ/(kg·K), ΔT=10K이면 m_dot≈23.9kg/s. 실제 설비 sizing이나 작업 지침이 아니다.

## 6. Dojo와 상용 GPU의 trade study
| 축 | 자체 accelerator | 상용 accelerator |
| --- | --- | --- |
| Architecture | workload-specific optimization 가능 | 범용 software stack과 생태계 |
| Development | silicon/packaging/firmware/compiler 공동 비용 | 외부 공급과 제품 선택 |
| Scale | 검증된 fabric과 yield가 선행 | 공급량과 integration 제약 |
| Flexibility | model changes에 따라 compiler/hardware 적합성 변화 | wide operator support 가능 |
| Economics | NRE, volume, yield, lifetime utilization | acquisition and operation cost |

2025년 기존 Dojo 방향 종료와 2026년 Dojo3 재개는 전략의 변화다. 현재 동일 D1/D2 아키텍처가 그대로 생산된다고 단정하지 않는다. AI6/AI7 연결 관련 발언도 전망이다. custom silicon이 GPU보다 무조건 저렴하거나 빠르다는 결론은 비교 workload 및 측정 경계 없이는 불가능하다.

## 7. High-speed interconnect와 post-silicon
가속기 간 통신에는 SI, PI, link training, equalization, error detection, memory ordering, fabric scheduling, collective software의 통합 검증이 필요하다. PCIe/SerDes/DDR 등 실제 인터페이스 종류와 속도는 플랫폼별로 확인해야 한다.
| 단계 | 평가할 근거 |
| --- | --- |
| Link bring-up | negotiated rate/width and authorized training logs |
| SI characterization | qualified eye/BER/margin test at approved settings |
| DMA correctness | reference data and completion integrity |
| Fabric concurrency | throughput and latency under multiple flows |
| Collective correctness | known input and aggregated output comparison |
| Long-duration | error counters, checkpoint consistency, thermal trend |
| Power transient | measured rail and system timing correlation |

BER 0 events는 BER=0을 뜻하지 않는다. 가상 독립 bit 오류의 95% one-sided 상한은 약 3/N. 10^12 bits에서 zero observed errors이면 3×10^-12 수준의 상한 모델이다. 실제 error bursts/BER 측정 조건은 별도 정의한다.

## 8. Fab: design, process, package, yield
~~~mermaid
flowchart LR
  A[Architecture / product specification] --> B[RTL / verification / physical design]
  B --> T[Tape-out]
  T --> W[Wafer fabrication and process control]
  W --> D[Wafer sort and binning]
  D --> P[Package and board integration]
  P --> S[Post-silicon bring-up and qualification]
  S --> M[Volume manufacturing and field feedback]
~~~
일반 fab-less/foundry/IDM flow로 실제 Tesla 내부 공정이 아니다. 제조 시설이 공사 중이라는 것과 공정 qualification·고객용 양품 생산 사이에는 장비 설치, process integration, yield learning, packaging, qualification, supply-chain readiness가 존재한다. 공정 node만으로 최종 성능과 비용을 결정하지 않는다.

가상 수율 계산: wafer-level die yield 0.8, package yield 0.95, board yield 0.98의 독립 조건부 곱은 0.7448이다. 실제 wafer yield의 공간 상관·die size·redundancy·repair와 검사 비용은 더 복잡하다. Tesla 또는 foundry의 실제 수율이 아니다.

## 9. 리더 관점의 검증계획
| ID | Test | Evidence | Product |
| --- | --- | --- | --- |
| DC-01 | accelerator golden compute | numerical comparison and software hash | NOT RUN |
| DC-02 | memory and host DMA | integrity and mixed workload | NOT RUN |
| DC-03 | high-speed fabric | authorized SI/BER and link qualification | NOT RUN |
| DC-04 | collective throughput | measured scaling efficiency | NOT RUN |
| DC-05 | training quality | convergence/time-to-quality at same task | NOT RUN |
| DC-06 | checkpoint continuity | independently validated restart | NOT RUN |
| DC-07 | thermal and site power | calibrated measurements and limits | NOT RUN |
| DC-08 | fab yield learning | approved lot-level data | NOT RUN |
| DC-09 | package and board | approved reliability and PVT | NOT RUN |
| DC-10 | deployment | versioned regression and field process | NOT RUN |

## 10. 출처
- [Tesla Q3 2026 Update p.7](https://assets-ir.tesla.com/tesla-contents/IR/TSLA-Q3-2026-Update.pdf), Cortex MW, year-end target, Austin fab.
- [Q3 2026 SEC 10-Q](https://www.sec.gov/Archives/edgar/data/1318605/000162828026066775/tsla-20260930.htm), 투자·기술 방향.
- [Bloomberg via Yahoo, 2026-01-18/19](https://sg.finance.yahoo.com/news/musk-says-tesla-restart-chip-193749809.html), Dojo3 재개 공개 발언 보도.
- [TechCrunch, 2025-08-11](https://techcrunch.com/2025/08/11/elon-musk-confirms-shutdown-of-tesla-dojo-an-evolutionary-dead-end/), 기존 Dojo 종료 관련 발언.
- [Reuters 2026-12-03](https://www.reuters.com/business/autos-transportation/tesla-scraps-ai45-chip-over-memory-bandwidth-issues-information-reports-2026-12-03/), Terafab 및 AI4.5 관련 취재 보도.
- [Tesla SI & Robotics](https://www.tesla.com/SI), training and silicon 방향.
