# Tesla AI4 · AI4.5 · AI5 · AI6 — 커스텀 AI 실리콘 설계와 검증

**기준일 2026-12-28 KST.** 공개 자료를 바탕으로 한 독립 엔지니어링 리더 리뷰. 테슬라 직원의 내부 문서나 회사의 공식 판정이 아니다. 공개 발표(A), 회사의 전망(T), 독립 보도(B), 일반 설계 가설·교육용 계산(D)을 분리한다. 제품 실측·차량/로봇 접속·실제 가속기 벤치마크는 하지 않았다. 실제 실행한 코드는 [공통 실험](../tesla-systems-engineering-lab.js) 및 [결과](../tesla-systems-engineering-lab-results.json)에 있다. 실제 제품 검증 항목은 모두 NOT RUN이다.

## 1. 기술 리더의 결론
성능을 결정하는 것은 TOPS의 크기만이 아니라 데이터를 어떤 형식으로, 어느 주기로, 어느 전력·메모리 예산 내에서 처리하는지이다. 차량은 배치 1에 가까운 실시간 추론과 물리적 열/전력 조건이 중요하고, 데이터센터는 대규모 배치·통신·가용성, 로봇은 배터리·관절 제어·시간 결정성까지 요구한다. 동일 SoC의 활용 범위를 넓히려면 이 세 workload의 요구를 각각 수치로 정의해야 한다.

## 2. 세대별 공개 근거
| 세대 | 확인한 사실 또는 전망 | 불명/주의 |
| --- | --- | --- |
| HW3/FSD computer | 2019 Autonomy Day의 두 칩 합산 144 TOPS 주장, 2020 IEEE Micro 논문에서 칩당 72 TOPS | 특정 정밀도·계산 관례·워크로드; 144를 단일 정책의 지속 처리량으로 해석하지 않음 |
| AI4/HW4 | 현재 차량의 FSD V15 기반 | 정확한 microarchitecture, 실효 BW, 전력·고장 허용 구조는 이 자료로 확정 불가 |
| AI4.5 | 2026-12-02 The Information, 12-03 Reuters: 대역폭 문제로 중단했다는 보도 | 익명 취재원; 사내 RCA, 공식 취소 확인, 최종 대체 설계 미확인 |
| AI5 | 2025 Q4 자료(2026-01-28 공개): AI4 대비 raw compute 10배, memory capacity 9배, block quantization/softmax 5배, 총 50배 성능 개선 목표 | 목표치이지 독립 실측 아님. capacity는 bandwidth가 아님; 세 수치를 곱하지 않음 |
| AI6 | 같은 자료의 2028 생산 계획 | 최신 세부 ISA/노드/패키지/실차 일정 확정 불가 |
| AI5 일정 | 2027 계획(1월 자료); 12월 주총 발언의 생산 전망 | 발표 시점이 다른 목표. 차량 적용과 최초 양산은 별개의 gate |

HW3 논문 DOI 10.1109/MM.2020.2975764: 당시 두 개의 독립 부팅 칩, 일반 CPU, ISP, NNA, video encoder 및 메모리 통합의 사례를 확인할 수 있다. 14nm·칩당 72 TOPS라는 역사적 공개 사양을 AI4 이후의 ISA, 코어 구성, 공정 또는 차량 이중화 구조로 복사하지 않는다. AI4.5 보도가 사실이라 해도 취소의 유일한 원인을 특정 LPDDR 제어기·PHY 결함으로 단정할 근거는 없다.

## 3. 시스템 요구사항에서 microarchitecture까지
~~~mermaid
flowchart LR
  C[Camera and sensors] --> I[Ingress and ISP]
  I --> M[Shared memory and DMA]
  M <--> N[Interconnect and SRAM]
  N <--> A[Inference kernels]
  N <--> CPU[Host firmware and runtime]
  A --> O[Policy outputs / UI]
  P[Power clock thermal monitors] -.-> A
  V[Independent safety and validation] -.-> O
~~~
일반 SoC의 개념적 블록. 실제 AI4/AI5 die floorplan이 아니다. 상위에서 camera cadence, tensor shape, batch, latency deadline, thermal envelope, memory footprint를 정의하고 하위 block으로 예산을 할당한다.

| Block | 주요 역할 | 실리콘 검증 |
| --- | --- | --- |
| BootROM / CPU | 초기 부팅·메모리 초기화·OS·제어 | 승인된 boot trace, cold/warm reset, version compatibility |
| ISP / ingress | 영상 수신 및 전처리 | pattern, frame IDs, exposure/capture skew |
| DMA / IOMMU | 메모리 접근·buffer 전달 | ownership, mapping, completion, coherency |
| NoC | 트래픽 전달·중재 | concurrent load, tail latency, QoS |
| SRAM | tile, weights/activation reuse | data retention, integrity, banking/stall |
| DRAM controller/PHY | 외부 메모리 접근 | training, throughput, latency, qualified PVT margin |
| Accelerator | MAC, elementwise, reductions | golden tensor, cycle count, rounding/saturation |
| Power/clock/reset | 동작점·초기화·절전 | rail/clock trace, transition/recovery |
| Safety monitor | fault reporting/containment | 독립적인 승인 시험과 추적 가능한 판정 |

## 4. AI4.5 이슈의 공학적 의미: 메모리 32GB vs 24GB
언론 보도에서 메모리 비용·대역폭 제약과 계획 변경을 언급했다. 용량은 모델이 들어가는지에 관련되고 대역폭은 주어진 deadline까지 데이터를 공급하는지에 관련된다. LPDDR의 pin rate R(Gbit/s), aggregate bus width W(bit)에서 peak BW=R W/8 GB/s. 8.5 Gbit/s, 128bit라는 **가상** 인터페이스라면 136GB/s이고 70% 효율 가정 시 95.2GB/s이다. 32GB를 장착한다고 반드시 BW가 증가하는 것은 아니다. 채널 수·rank·타이밍·controller·활성 traffic이 중요하다.

실제 memory issue 분류:
- capacity fit: weight, KV/cache, activation, scratch, metadata, fragmentation과 reserved 영역
- throughput: sustained read/write, burst length, stride, bank conflicts, row buffer, refresh
- latency: queue, read/write turnaround, arbitration, concurrent display/ISP, p99/max
- SI/PI: eye margin, training, voltage/temp/frequency, PDN droop, jitter, ECC/counters
- software: tiling, layout, fusion, prefetch, allocator, DMA reuse, scheduling

공개 정보로 어느 항목이 실제 AI4.5 병목인지 단정할 수 없다. 검증은 한 변수씩 통제한 microbenchmark와 동일 모델의 시스템 trace를 연계하는 방향으로 진행해야 한다.

## 5. Roofline 실험: 10배 TOPS가 소용없는 조건
P_attainable=min(P_peak,BW*I), I는 ops/byte. 가상의 네 개 플랫폼을 동일 intensity에서 실행했다. 단위 TOPS, BW=십진 GB/s. AI4/5 사양이 아니다.

| 모델 | Peak TOPS | BW GB/s | Ridge I | I=10 | 100 | 500 | 1000 | 2000 | 10000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline | 100 | 100 | 1000 | 1 | 10 | 50 | 100 | 100 | 100 |
| compute_10x_only | 1000 | 100 | 10000 | 1 | 10 | 50 | 100 | 200 | 1000 |
| compute_10x_bw_2x | 1000 | 200 | 5000 | 2 | 20 | 100 | 200 | 400 | 1000 |
| compute_10x_bw_5x | 1000 | 500 | 2000 | 5 | 50 | 250 | 500 | 1000 | 1000 |

~~~mermaid
xychart-beta
  title "Hypothetical memory-bound workload I=100 ops/B"
  x-axis ["base","10x compute","2x BW","5x BW"]
  y-axis "TOPS upper bound" 0 --> 50
  bar [10,10,20,50]
~~~
100→1000 TOPS로 10배 높여도 BW 100GB/s의 low-intensity workload는 10 TOPS로 동일. BW 5배 조건에서는 50 TOPS. 실제 accelerator는 roof보다 낮을 수 있다. 따라서 workload별 roof·stall·latency를 같이 기록해야 한다.

## 6. 실제 실행: 64x64 matmul tiling과 메모리 접근
정수 행렬을 생성하여 naive golden과 네 tile 크기의 결과를 원소마다 비교했다. 모델의 external bytes는 input 1 byte, output/accumulator 4 byte, local tile footprint=6T², 완벽한 tile 재사용 가정이다. 실제 JS heap/cache traffic이나 Tesla SRAM 크기가 아니다.

| Tile | Local footprint B | Modeled external B | Ops/B | Golden |
| ---: | ---: | ---: | ---: | --- |
| 4 | 96 | 147456 | 3.556 | PASS |
| 8 | 384 | 81920 | 6.400 | PASS |
| 16 | 1536 | 49152 | 10.667 | PASS |
| 32 | 6144 | 32768 | 16.000 | PASS |

naive 모델: 540,672 bytes, 0.970 ops/B. 32 tile: 32768 bytes, 16 ops/B; 모델상 16.5배 traffic 감소. 실제 kernel은 타일 적재 비용, bank layout, double buffering, alignment, padding, compute utilization 등의 제약을 추가해야 한다.

~~~mermaid
flowchart LR
  DRAM[External memory] --> TA[Tile A SRAM]
  DRAM --> TB[Tile B SRAM]
  TA --> MAC[MAC array]
  TB --> MAC
  MAC --> C[Local accumulator tile]
  C --> DRAM
~~~

## 7. Quantization · Softmax · Transformer와 AI5
표준 QKV projection, attention score, reduction/normalization, feed-forward, residual·norm에서 연산 종류와 memory pressure가 다르다. INT8/FP16/저정밀 block format의 정확한 AI5 정의는 미확인. 일반적인 symmetric quantization q=clip(round(x/s),-127,127), x_hat=sq. block 단위 scale은 outlier에 덜 민감할 수 있지만 scale metadata, reduction·변환 비용과 정확도 평가가 필요하다.

Softmax의 exp, max reduction, sum reduction, division은 일반 MAC array와 다른 특성을 가진다. 전용 하드웨어는 kernel 처리의 병목을 줄일 가능성이 있지만 mask, all-invalid input, saturation, near-tie ranking, long sequence를 검증해야 한다. 5배 softmax/quantization 목표를 모든 모델에 그대로 적용하지 않는다. [Reality View 기존 실험](../AI와로봇_ai-robotics/tesla-reality-view-lab-results.json)과 연결한다.

## 8. 전력과 실시간 제약
P_dynamic≈αCV²f. leakage·DRAM I/O·power conversion·board cooling을 더해야 한다. 가상으로 차량 평균 180Wh/km, 60km/h, 추가 100W 연속 소비라면 1.67Wh/km 증가(약 0.93%); 실제 차량은 duty·온도·속도에 따라 달라진다. AI5/AI6를 로봇에서 차량으로 이식하는 경우 functional safety, 온도 등급, 장기 공급, 전력 및 메모리 구성까지 다시 평가해야 한다.

Amdahl: S=1/(1-f+f/s). 모델 전체의 60%만 10배 빨라지면 전체 2.17배다. capture·pre/post processing·DRAM stalls·UI·전원 제한 등 미가속 항을 분리한다.

## 9. Post-Silicon validation plan
| ID | Test | 핵심 증거 | 실제 제품 |
| --- | --- | --- | --- |
| AI-01 | Boot/reset/clock | boot reason, epoch, firmware manifest | NOT RUN |
| AI-02 | DDR/LPDDR qualification | integrity, training, BW/latency vs approved PVT | NOT RUN |
| AI-03 | Memory mixed load | read/write mix, QoS, p99/p999 | NOT RUN |
| AI-04 | NNA numerical | fixed golden tensor, tolerance, layer diff | NOT RUN |
| AI-05 | DMA/coherency | sequence, CRC, visibility, ownership | NOT RUN |
| AI-06 | Kernel compiler | model/compiler/hash, golden result and cycles | NOT RUN |
| AI-07 | Thermal/power | power rail, clocks, throttling, latency trace | NOT RUN |
| AI-08 | Multi-interface SI | approved high-speed link characterization and BER | NOT RUN |
| AI-09 | Version migration | compatibility and regression | NOT RUN |
| AI-10 | Functional safety | approved independent safety evidence | NOT RUN |

Bring-up 순서: power/reset/clocks → CPU/boot → DRAM → interconnect/interrupt/DMA → accelerator golden → camera/system mixed workload → PVT/endurance → reviewed release. 각 단계에서 raw log, source clock, chip/board revision, model/software hash, environmental settings을 남긴다. 예: DMA throughput 저하를 memory PHY 오류와 단정하지 않고 integrity counters, controller stalls, CPU interrupt rate, data size, burst pattern의 상관 관계를 검토한다.

## 10. 리더의 go/hold 질문
1. model footprint와 worst-case memory traffic이 동시에 budget에 맞는가?
2. peak가 아닌 sustained performance의 조건을 공개할 수 있는가?
3. vehicle/robot/datacenter 각각의 power 및 safety 요구가 분리돼 있는가?
4. 새 kernel이 golden numerical accuracy와 tail latency를 모두 만족하는가?
5. 칩 간 기능이 동일해 보여도 공정/패키지/메모리 리비전에 대한 회귀가 닫혔는가?
현재 공개 자료로는 Tesla AI4.5 내부 RCA 및 AI5/AI6 release sign-off를 할 수 없다.

## 11. 출처
- [Tesla 2025 Q4 update (SEC, 2026-01-28)](https://www.sec.gov/Archives/edgar/data/1318605/000162828026003837/exhibit991.htm), AI5 목표.
- [Tesla Q3 2026 10-Q](https://www.sec.gov/Archives/edgar/data/1318605/000162828026066775/tsla-20260930.htm), 기술·공급망 방향.
- [Reuters 2026-12-03](https://www.reuters.com/business/autos-transportation/tesla-scraps-ai45-chip-over-memory-bandwidth-issues-information-reports-2026-12-03/), AI4.5 취소 보도.
- [The Information 2026-12-02](https://www.theinformation.com/articles/tesla-cancels-ai-chip-vehicles-leaving-gap-hardware-roadmap/), 원보도 공개 범위.
- [Tesla 2026 shareholder meeting transcript](https://stockanalysis.com/stocks/tsla/transcripts/775937-agm-2026/), CEO 발언과 전망.
- [Compute Solution for Tesla's Full Self-Driving Computer, IEEE Micro 2020](https://doi.org/10.1109/MM.2020.2975764), 역사적 HW3.
- [Tesla SI & Robotics](https://www.tesla.com/SI), 자체 inference chip 개발 목표.
- [Roofline model, Williams et al.](https://doi.org/10.1145/1498765.1498785), 일반 성능 분석법.
