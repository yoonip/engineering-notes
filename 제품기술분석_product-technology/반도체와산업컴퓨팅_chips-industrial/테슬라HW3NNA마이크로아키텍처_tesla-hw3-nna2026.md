# Tesla HW3 FSD Computer — 실제 공개된 SoC·NNA 마이크로아키텍처와 Post-Silicon 검증

**2026-12-29 KST · 독립 엔지니어링 설계 검토.** 회사 공식 자료·규제기관 문서·역사적 공개 발표·일반 공학 이론과 가상 실험을 구분한다. Tesla 내부 설계 문서나 실제 직원의 판단을 대변하지 않는다. [공통 실행 코드](../tesla-reliability-perception-lab.js) · [실행 결과](../tesla-reliability-perception-lab-results.json). 코드 재실행과 74개 assertion 결과 일치 확인. 실제 차량·칩·센서·배터리의 제품 검증은 NOT RUN이다.

## 1. HW3를 독립적으로 연구하는 이유
기존 [AI4·AI5·AI6 연구](테슬라AI실리콘과메모리시스템_tesla-ai-silicon2026.md)는 차세대 칩과 메모리 병목을 다룬다. 여기서는 Tesla 엔지니어가 2020년 IEEE Micro에 공개한 "Compute Solution for Tesla’s Full Self-Driving Computer" 및 2019년 4월 22일 Autonomy Investor Day의 기술 설명을 근거로 HW3의 실제 역사적 architecture를 검토한다. 논문 DOI 원문 페이지는 이번 조회에서 접근되지 않았으므로 DOI 서지정보 및 공개된 논문 텍스트 전재, 발표 transcript를 대조하였다. 현재 AI4 또는 AI5에도 동일 구조·정밀도·CPU가 사용된다고 주장하지 않는다.

## 2. 공개 사양과 수치의 경계
| 항목 | 역사적 HW3 공개 사양 | 해석 |
| --- | --- | --- |
| FSD computer | 2개 FSD SoC | 독립 부팅 및 독립 OS 실행에 관한 제조사 설명 |
| General CPU | Cortex-A72 12 cores, 2.2GHz (2019 발표) | 일반 처리 경로, 모든 CPU가 NNA와 같은 역할 아님 |
| NNA | 2 per SoC | neural-network accelerator |
| NNA MAC array | 96×96 | 9,216 MAC cells per array |
| NNA local SRAM | 32MB per NNA | 각 NNA의 local storage, 전체가 동일 latency의 공유 메모리는 아님 |
| Accelerator frequency | 2GHz | 당시 shipping target |
| Inference peak | 약 72 TOPS per chip (논문) | 저정밀 integer 연산, workload 실측 throughput 아님 |
| NNA accumulator | 30-bit local accumulation | 정확한 overflow handling은 추정하지 않음 |
| DRAM | LPDDR4, 68GB/s nominal peak (발표) | 단일 SoC 기준 역사적 공개 값 |
| Power | sub-40W per chip TDP 목표/설명 | 실제 board power 및 worst-case 차량 전력 아님 |

96²×2GHz×2 ops/MAC=36.864 TOPS/array. 두 배열의 단순 arithmetic peak=73.728 TOPS. 논문의 36/72 TOPS와는 공개 사양 반올림·표현 범위에 차이가 있다. 2개의 FSD 칩이 있다는 사실만으로 한 모델이 144 TOPS를 모두 이용하는 것은 아니다. 독립 실행, redundancy, 실제 workload scheduling의 관계가 필요하다.

~~~mermaid
flowchart TD
  C[Camera inputs] --> I[ISP]
  I --> D[External DRAM / memory controller]
  CPU[General CPU] <--> N[On-chip interconnect]
  D <--> N
  N <--> A[NNA0: 32MB SRAM + 96x96 MAC]
  N <--> B[NNA1: 32MB SRAM + 96x96 MAC]
  N <--> G[GPU / video processing]
  S[Safety subsystem and independent evidence] -.-> N
~~~
역사적 공개 블록을 일반적으로 재구성한 개념도이다. 실제 PCB/NoC route, 주소·레지스터, 안전 제어 세부 사항은 포함하지 않는다.

## 3. CPU와 NNA가 수행하는 작업
CPU는 OS·driver·general software 및 control tasks를 담당할 수 있다. NNA는 정형적인 dot product, convolution/GEMM 및 후처리를 고효율로 실행하도록 특화한다. ISP, video encoder, GPU의 목적도 별도이다. 이 구조의 핵심은 CPU 하나가 전체 inference를 계산하기보다 각 장치의 역할과 데이터 전달을 최적화하는 heterogeneous computing이다.

| 기능 | 중요한 검증 문제 |
| --- | --- |
| CPU/OS | boot, exception, memory and interrupt semantics |
| ISP | reference input, output format and capture timing |
| NNA | numerical equivalence, operand reuse, tile occupancy |
| DRAM/NoC | integrity, effective bandwidth, mixed-load tails |
| GPU/video | scheduling, buffer format and displayed data age |
| Power/clock | frequency margin, workload thermal behavior |
| System integration | independent reference, versioning, end-to-end latency |

## 4. Dot-product engine의 일반화된 수학
C=A×B에서 C_ij=Σ_k A_ik B_kj. 96-element activation vector와 96-element weight vector의 outer product를 누적하면 96×96 결과 tile을 만들 수 있다. 논문은 결과를 SIMD 후처리로 넘기면서 다음 누적을 진행할 수 있도록 구성한 역사적 datapath를 설명한다. 8-bit signed/unsigned input과 30-bit accumulator, SIMD의 다양한 intermediate type을 구분한다. 실제 compiler instruction stream 또는 register encoding은 공개 확인 범위가 아니다.

~~~mermaid
flowchart LR
  W[Weight tile SRAM] --> A[96x96 MAC array]
  V[Activation tile SRAM] --> A
  A --> C[Local accumulation]
  C --> P[SIMD / requantization]
  P --> O[Output activation storage]
~~~

## 5. 실제 실행: 배열의 shape utilization
M×K와 K×N의 GEMM을 가정하고 M,N을 각각 96의 배수로 padding하는 **단순한 가상 mapping**을 비교한다. actual useful MACs=M*N*K, ideal padded slots=ceil(M/96)*96*ceil(N/96)*96*K. 이 결과는 HW3 compiler의 실제 mapping, scheduling, tiling policy, measured utilization이 아니다.

| GEMM M×N×K | Padded M×N | Useful MACs | Ideal slots | Shape occupancy |
| --- | --- | ---: | ---: | ---: |
| 48×48×64 | 96×96 | 147,456 | 589,824 | 25.00% |
| 96×96×64 | 96×96 | 589,824 | 589,824 | 100.00% |
| 97×97×64 | 192×192 | 602,176 | 2,359,296 | 25.52% |
| 192×96×256 | 192×96 | 4,718,592 | 4,718,592 | 100.00% |
| 192×193×256 | 192×288 | 9,486,336 | 14,155,776 | 67.01% |
| 256×256×512 | 288×288 | 33,554,432 | 42,467,328 | 79.01% |

~~~mermaid
xychart-beta
  title "Synthetic padded-array shape occupancy"
  x-axis ["48x48","96x96","97x97","192x96","192x193","256x256"]
  y-axis "percent" 0 --> 100
  bar [25,100,25.524,100,67.014,79.012]
~~~
97×97의 단순 padding에서는 useful occupancy가 25.52%이지만, 이것을 실제 HW3가 반드시 겪는 74.48% 손실로 해석하지 않는다. 여러 small tensors의 packing, different loop ordering, layer fusion, partitioning 등 mapping에 따라 달라질 수 있다. 실제 논문이 언급한 당시 특정 network의 80% 이상 utilization과 이 가상 shape ratio는 서로 다른 조건과 정의를 가진다.

별도 23×29×17 local integer GEMM을 tile 4/8/16으로 실행하고 667개 출력값 각각을 naive golden과 비교했다. 세 경우 mismatch 0. 이 실행은 Javascript의 정확한 소규모 정수 합 비교이며 Tesla NNA의 latency나 성능을 측정하지 않았다.

## 6. Accumulator precision과 golden reference
30-bit signed range를 **가정**한 일반적인 보수적 arithmetic bound는 최대 양수 2^29−1을 최대 양의 곱으로 나눈 floor이다.

| Generic input bound | Maximum positive product | Conservative sum terms |
| --- | ---: | ---: |
| signed_int8_absolute_product | 16,384 | 32,767 |
| unsigned_int8_max_product | 65,025 | 8,256 |

실제 HW3 내부의 overflow policy, signedness, saturation, bias, intermediate rescaling, compiler partition이 이 가정과 동일하다는 근거는 없다. real validation에서는 compiler의 actual operator semantics와 data type contract를 먼저 확보하고 reference와 비교해야 한다. 정상·극값·음수·padding·partial tiles·rounding·reduction order를 구분한다.

## 7. SRAM, DRAM, arithmetic intensity
외부 DRAM bandwidth 68GB/s와 nominal 72TOPS를 단순 roofline으로 연결하면 ridge point는 약 1058.8 ops/byte. 단, 이 값은 chip-level peak와 외부 memory peak를 동일 arithmetic boundary에 놓은 상한 모델이다. local SRAM/NoC, weight reuse, activation reuse, memory compression 및 real operator mix를 제외한 계산이다.
SRAM 32MB를 weight만 담는다고 가정하면 nominal 32M INT8 values이다. 실제는 activation, intermediates, alignment, double-buffer, allocator reserved space를 고려해야 한다. 2 NNA의 SRAM을 무조건 한 모델에 통합 사용할 수 있다고 단정하지 않는다.

## 8. Timing closure와 post-silicon correlation
논문의 역사적 설명에는 최종 2GHz보다 높은 설계 timing target을 설정하고, silicon characterization 이후 power/performance 범위를 고려했다는 내용이 있다. 이 사실을 실제 시험 수치나 AI4 signoff requirement로 복제하지 않는다.
- Pre-silicon: RTL simulation, emulation, timing and power analysis.
- First silicon: approved power/reset/clock, boot and SRAM checks.
- Characterization: measured frequency, voltage, temperature, correctness and power.
- Integration: realistic workload, throughput/tail, independent functional evidence.
- Production: lot variation, screening, yield, field returns and corrective action.

PVT margin은 명목 주파수에서 한 번 PASS한 사실과 다르다. Timing/voltage/temperature 변화에 numerical correctness와 system behavior가 동시에 유지되는지 확인해야 한다.

## 9. 독립 DVP&R
| ID | Test | Required evidence | Product |
| --- | --- | --- | --- |
| HW3-01 | Boot and hardware identity | approved chip/board and firmware manifest | NOT RUN |
| HW3-02 | MAC numerical reference | signed/unsigned golden vectors and tolerance | NOT RUN |
| HW3-03 | Tile and shape semantics | partial tile and padding correctness | NOT RUN |
| HW3-04 | Local SRAM | approved integrity and capacity characterization | NOT RUN |
| HW3-05 | DRAM/NoC | mixed workload bandwidth and latency evidence | NOT RUN |
| HW3-06 | Compiler and driver | versioned artifacts and reference outputs | NOT RUN |
| HW3-07 | Accelerator PVT | calibrated qualified timing and power data | NOT RUN |
| HW3-08 | Independent compute paths | approved system-level safety evidence | NOT RUN |
| HW3-09 | End-to-end inference | capture-to-output trace and correctness | NOT RUN |
| HW3-10 | Production and reliability | lot evidence and reviewed field findings | NOT RUN |

## 10. 출처
- [Tesla engineers, IEEE Micro 40(2), 2020, DOI 10.1109/MM.2020.2975764](https://doi.org/10.1109/MM.2020.2975764), DOI 페이지 직접 조회 실패.
- [공개 논문 텍스트 전재](https://studylib.net/doc/27214943/compute-solution-for-teslas-full-self-driving-computer), 원문 전체 이미지 확인 아님.
- [2019 Autonomy Investor Day transcript](https://stockanalysis.com/stocks/tsla/transcripts/24777-autonomy-investor-day-2019/).
- [Tesla SI & Robotics](https://www.tesla.com/SI), silicon development/validation의 공개 업무 설명.

**리더 검토:** NNA 배열 규모는 설계의 출발점이다. 실제 제품 성능을 결정하는 것은 workload mapping, memory reuse, numerical correctness, clock/thermal constraints와 독립적인 system verification이다. 역사적 HW3는 이를 구체적으로 학습할 좋은 공개 사례이다.
