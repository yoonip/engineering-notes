# Tesla Dojo D1 · Training Tile — 연산 노드, 분산 SRAM, 수치 형식, 고급 패키징

**2026-12-28 KST · 공개자료 기반 독립 엔지니어링 리더 설계 검토.** Tesla 직원의 의견, 비공개 설계 문서 또는 제품 적합 판정이 아니다. 회사 공개 사실과 역사적 사양, 독립 자료, 일반 공학 이론, 설명용 가정을 구분한다. [공통 실험 코드](../tesla-deep-systems-lab.js) · [실행 결과 JSON](../tesla-deep-systems-lab-results.json). 126개의 교육용 assertion을 실행하고 GitHub 소스 재조회 후 함수 실행 결과와 비교했다. 실제 Tesla 제품 또는 설비에 연결하거나 측정하지 않았다. 모든 제품 DVP 항목은 NOT RUN이다.

## 1. 검토 범위와 공개 근거
이 글은 2021 AI Day 및 2022 Hot Chips 34에서 공개한 **역사적 D1/Dojo v1 설계**를 심층 검토한다. 현재 Cortex의 상용 GPU cluster나 2026년 Dojo 3 재개 관련 전망의 실리콘 사양으로 전용하지 않는다. [기존 Cortex·Dojo·Terafab 보고서](테슬라CortexDojo반도체공장_tesla-compute-infrastructure2026.md)와 [TTPoE 보고서](테슬라TTPoE와AI패브릭_tesla-ttpoe2026.md)는 시스템·전송 관점이며, 여기서는 die 내부의 분산 memory/compute, topology, numerical formats 및 assembly를 다룬다.

| 공개 역사적 사양 | 값 | 해석 |
| --- | --- | --- |
| D1 공정 | TSMC 7nm | Hot Chips 전재, 현재 AI5 공정 아님 |
| Die | 354 processing nodes, 440MB SRAM | rounded public values |
| Node local SRAM | 약 1.25MB | 주소·실효 usable capacity 불명 |
| 저정밀 peak | 약 362 TFLOPS/die | 당시 BF16/BFP16·CFP8 표기의 정밀도 및 계산 경계 확인 필요 |
| FP32 peak | 약 22 TFLOPS/die | 실제 training 성능 아님 |
| Tile | 5×5 D1 dies, 약 11GB SRAM | 25 known-good dies |
| Tile power | 약 15kW delivery envelope | 실측 평균 소비전력 아님 |
| Tile edge | 4.5TB/s per edge (HC34 기사 표기) | 2021 자료의 양방향 합산 등과 단순 비교 금지 |

Hot Chips 자료의 노드와 die의 수치는 반올림되어 있어 354×1.25=442.5MB와 공개 440MB 사이에 차이가 있다. 공개 숫자에 임의의 SRAM 예약량을 역산하지 않는다. 저정밀 peak, edge BW, power는 시험 조건·방향·정밀도·활성화에 따라 해석한다.

## 2. Node-level architecture
~~~mermaid
flowchart LR
  S[Local SRAM] <--> P[Scalar and vector execution]
  P <--> V[Matrix / vector arithmetic]
  S <--> N[Network interface]
  N <--> M[2D mesh neighbors]
  C[Compiler placement and data movement] -.-> P
  C -.-> N
~~~
개념 블록. 역사적 HC34 설명은 개별 node의 CPU·SRAM·통신 interface 및 자체 ISA를 강조한다. 이 설계는 일반 ARM 또는 x86 CPU 클러스터라는 뜻이 아니다. instruction encoding, full RTL, timing closure, hardware configuration 및 현재 product usage는 공개되지 않았다.

Memory locality의 목표는 operand를 연산 가까이 두고 외부 이동을 최소화하는 것이다. 데이터가 SRAM에 fit하지 않거나 remote access가 잦아지면 communication이 병목이 될 수 있다. 분산 SRAM 440MB가 모든 node에서 단일 latency로 접근 가능한 L3 cache라는 뜻이 아니다.

## 3. Chip-to-tile-to-system의 계층적 구성
~~~mermaid
flowchart TD
  N[Training node] --> D[D1 die: 354 nodes]
  D --> T[Training tile: 25 dies]
  T --> S[Tray / tile network]
  S --> C[Cabinet / system]
  H[Host and Dojo interface processor] <--> S
~~~
DIP는 host와 compute plane 간 데이터 staging에 관한 공개 설명이다. 기존 PCIe Gen4 언급을 현재 Dojo3나 AI5 host interface의 확정 사양으로 해석하지 않는다.

아래는 **rounded public die rating × die count** 산술이다. 150 및 3,000 dies는 역사적 six-tile tray/120-tile scale을 설명하기 위한 계층 규모 예시다. 모든 die가 같은 workload에서 peak로 동작한다는 뜻이 아니다.

| D1 dies | Nodes | Nominal SRAM GB | Nominal low-precision PFLOPS |
| ---: | ---: | ---: | ---: |
| 1 | 354 | 0.44 | 0.362 |
| 25 | 8,850 | 11 | 9.05 |
| 150 | 53,100 | 66 | 54.3 |
| 3000 | 1,062,000 | 1320 | 1086 |

실효 성능 = peak × utilization이라는 단순 표현도 utilization의 정의가 필요하다. collective wait, layout transformation, boundary communication, unused tiles, numerical format, checkpoint, compiler mapping을 분리한다. FLOPS를 real-time 차량 inference TOPS와 단순 비교하지 않는다.

## 4. 2D mesh의 물리적 의미
일반 직사각형 mesh에서는 Manhattan distance |x1−x2|+|y1−y2|가 최소 link hop 수다. uniform traffic, noncongested topology, no failed links를 가정하고 self pair를 제외하여 모든 ordered pair를 열거했다. 이는 실제 Dojo topology/라우팅·네트워크 성능 simulator가 아니다.

| Generic mesh | Ordered pairs | Mean hops | P95 hops | Diameter | Vertical-cut links |
| --- | ---: | ---: | ---: | ---: | ---: |
| 5×5 | 600 | 3.333 | 6 | 8 | 5 |
| 8×8 | 4,032 | 5.333 | 10 | 14 | 8 |
| 16×16 | 65,280 | 10.667 | 20 | 30 | 16 |

~~~mermaid
xychart-beta
  title "Generic mesh average and worst hop counts"
  x-axis ["5x5","8x8","16x16"]
  y-axis "hops" 0 --> 30
  bar [3.333,5.333,10.667]
  bar [8,14,30]
~~~
평균 hop과 diameter가 scale에 따라 증가한다. mesh의 cut을 가로지르는 link가 h개이고 각 방향 link capacity가 b라면 한 방향의 ideal vertical cut BW=h*b. 전체 traffic pattern이 local인지 global인지에 따라 병목이 다르다. 실제 communication latency는 switch/route, physical layer, buffering, contention, retransmission, endpoint synchronization 등에 의존한다.

## 5. Compiler와 distributed execution
공개 발표에서 software/compiler가 topology를 고려한다는 점이 중요하다. 일반 분산 계산에서 tensor tile을 local memory에 배치하고 연산에 필요한 operand의 전달을 최소화한다. tensor partition, communication volume, synchronization dependency, numerical equivalence, memory footprint를 함께 검증한다. D1 공개 설명에는 configurable floating-point와 별도 통신 기능이 포함되나 정확한 compiler instruction scheduling 및 실제 layer mapping은 미확인이다.

| 설계 선택 | 잠재 장점 | 검증 항목 |
| --- | --- | --- |
| Local SRAM | 낮은 data movement | address coverage, integrity, capacity |
| Fine-grained compute node | 높은 공간적 parallelism | mapping balance, workload utilization |
| 2D fabric | 반복 가능한 scale-up | edge/cut traffic, latency distribution |
| Custom ISA | workload-specific support | compiler correctness, numerical semantics |
| System integration | dense interconnect | assembly, SI/PI, thermal and reliability |

## 6. BF16 정밀도와 실제 실행한 rounding reference
IEEE binary32 표현을 BF16 형식으로 줄이는 일반적인 교육 예제다. BF16은 1 sign bit, 8 exponent bits, 7 fraction bits를 갖는다. FP32와 비슷한 exponent range를 유지하지만 fraction precision은 낮다. 코드는 finite float32 입력에 대해 round-to-nearest-even을 적용한다. Tesla CFP8/CFP16, BFP16의 세부 구현 및 accumulator와 동일하다고 주장하지 않는다.

| FP32 입력 | BF16 표현 | Relative error |
| ---: | ---: | ---: |
| 0.0000099999997 | 0.000010013580 | 0.1358% |
| 0.0010000000 | 0.00099945068 | 0.0549% |
| 0.10000000 | 0.10009766 | 0.0977% |
| 1.0030000 | 1.0000000 | 0.2991% |
| 1.0050000 | 1.0078125 | 0.2799% |
| 3.1415927 | 3.1406250 | 0.0308% |
| 100.10000 | 100.00000 | 0.0999% |
| 12345.670 | 12352.000 | 0.0513% |

1.0과 다음 representable BF16 값의 간격은 1/128. 1+1/256은 정확한 midpoint이므로 even significand인 1.0으로 반올림된다. 코드에서 midpoint 양쪽을 검산하였다. 특수 NaN payload, overflow/subnormal, actual hardware flush-to-zero 등 전체 conformance 시험은 하지 않았다.

실무 numerical verification에서는 dtype, accumulation, rounding, saturation, special values, reduction order 및 model-level downstream quality를 별도로 평가한다. 저정밀 peak를 높여도 모델 학습 품질과 수렴이 유지된다는 증거가 필요하다.

## 7. Known-good die와 패키징의 제조 수율
25개 die를 모두 검증 없이 독립적으로 선택한다는 단순 가정에서 모두 정상일 확률 p^25. 실제 wafer의 spatial correlations, test escape, redundancy, bonding defects, rework, package yield는 제외한다.

| 가상 die success | Unscreened all 25 pass | 별도 screened assembly 가정 |
| ---: | ---: | ---: |
| 80.0% | 0.3778% | 98% (가정) |
| 90.0% | 7.1790% | 98% (가정) |
| 95.0% | 27.7390% | 98% (가정) |
| 99.0% | 77.7821% | 98% (가정) |
| 99.9% | 97.5298% | 98% (가정) |

오른쪽 98%는 별도 가상의 조건부 assembly 성공률로, 왼쪽과 같은 실험의 측정값이 아니다. wafer sort를 거친 known-good dies도 assembly yield가 100%가 되지는 않는다. 테스트 비용·false reject·escape·package integrity의 전체 수율 budget이 필요하다.

## 8. 전력·열·기계 및 실리콘 검증
수 kW급 다중 die packaging의 핵심은 전력 공급, heat removal, package warpage/thermal expansion, high-density interconnect와 serviceability이다. tile envelope 15kW를 D1 die 25개의 실측 소비전력으로 나누지 않는다. 전압·전류·cooling topology 및 actual hotspot은 공개 자료로 확정할 수 없다. 시스템 성능 시험은 compute workload와 interconnect stress, power and cooling, numerical output을 동일 시간축에서 평가해야 한다.

## 9. 독립 DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| D1-01 | Node numerical semantics | reviewed reference tensors and special-value coverage | NOT RUN |
| D1-02 | Local SRAM integrity | authorized golden data and qualified memory tests | NOT RUN |
| D1-03 | Multi-node data movement | reference workload and completion accounting | NOT RUN |
| D1-04 | Fabric performance | topology-defined load and calibrated timing | NOT RUN |
| D1-05 | Compiler mapping | versioned allocation and numerical comparison | NOT RUN |
| D1-06 | Die sort and package | authorized known-good-die and assembly evidence | NOT RUN |
| D1-07 | SI/PI | qualified interconnect and rail characterization | NOT RUN |
| D1-08 | Thermal envelope | measured workload power and temperature | NOT RUN |
| D1-09 | System scaling | time-to-quality and effective utilization | NOT RUN |
| D1-10 | Long-duration reliability | controlled qualification and versioned failure review | NOT RUN |

## 10. 근거
- [DOJO: The Microarchitecture of Tesla’s Exa-Scale Computer, HC34 2022, DOI 10.1109/HCS55958.2022.9895534](https://doi.org/10.1109/HCS55958.2022.9895534), 서지·초록 확인.
- [Hot Chips 34 keynote, Tesla, 2022](https://www.youtube.com/watch?v=ZL2aD4fKCS4), 공개 설명 확인, 전체 영상 판독 아님.
- [ServeTheHome, HC34 microarchitecture, 2022-08-23](https://www.servethehome.com/tesla-dojo-ai-system-microarchitecture/).
- [ServeTheHome, HC34 system packaging, 2022-08-23](https://www.servethehome.com/tesla-dojo-custom-ai-supercomputer-at-hc34/).
- [VLSI Korea Museum, Tesla Dojo D1](https://museum.vlsi.kr/objects/tesla-dojo-d1/), 공개 사양 정리와 출처 확인.
- [Tesla AI Day 2022 transcript](https://stockanalysis.com/stocks/tsla/transcripts/32847-ai-day-2022/), 회사 발표 전재.

**리더의 결론:** compute scale과 memory locality를 함께 개선하려는 역사적 D1의 시도는 자체 accelerator 개발을 이해하는 중요한 사례다. 하지만 chip peak, mesh 규모, 실제 학습 처리량·비용·유용성은 별개의 증거이다.
