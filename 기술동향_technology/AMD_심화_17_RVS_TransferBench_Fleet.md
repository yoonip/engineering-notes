# AMD 기술 심화 17 — ROCm Validation Suite, TransferBench, Optiq, Device Metrics Exporter와 GPU Fleet Acceptance
> 조사일 2026-12-29. 공개 ROCm/Instinct 문서를 바탕으로 실제 데이터센터 검증 업무의 도구·증거·판정 경계를 분석한다. 이 문서는 AMD 내부 시험 규격이나 현장 실측 결과가 아니다. 설치된 release에 대응하는 문서와 공식 GPU/platform별 설정을 사용해야 한다.
> [심화 3: RAS](AMD_심화_03_DPU_RAS_Confidential_Computing.md) · [심화 6: Validation](AMD_심화_06_DFT_Manufacturing_Validation.md) · [심화 16: 분산 AI](AMD_심화_16_DistributedAI_RCCL_rocSHMEM.md)

## 1. 시스템 검증 도구의 목적과 계층
AMD Instinct Customer Acceptance Guide [1]는 node validation과 cluster/fabric validation의 2단계 접근을 설명한다. 개별 GPU가 정상이어도 PCIe topology, NIC locality, BIOS, firmware, cooling, driver/library 조합 및 rack infrastructure 때문에 전체 시스템이 요구 성능에 도달하지 못할 수 있다. 반대로 단일 application의 느린 처리율만으로 hardware defect를 확정할 수 없다.

~~~mermaid
flowchart TD
 A["SUT inventory + product requirements"] --> B["Host, firmware, driver compatibility"]
 B --> C["Individual device health"]
 C --> D["HBM / compute / PCIe / xGMI tests"]
 D --> E["Node-level baseline"]
 E --> F["Fabric / NIC / topology"]
 F --> G["Multi-node workload + application quality"]
 G --> H["Acceptance / hold / first-failure evidence"]
 H --> M["Fleet monitoring and controlled regression"]
~~~

검증 조직은 test intent, product requirement, exact tool/version/configuration, input workload, raw results와 triage decision을 연결해야 한다. PASS라는 문자열만 저장하면 다른 firmware 또는 node와 비교할 수 없다.

| 도구 | 관측 대상 | 실제 역할 | 제한 |
|---|---|---|---|
| RVS | GPU/platform 기능과 stress/performance | module 기반 qualification/diagnostic | 모든 workload와 결함을 cover하지 않음 |
| TransferBench | CPU/GPU/NIC 간 동시에 실행되는 memory movement | 경로별/engine별 전송 성능 | host/app의 전체 latency가 아님 |
| BabelStream | GPU global memory synthetic kernels | 지속적인 memory bandwidth | HBM 물리 최대치와 같지 않음 |
| RCCL | GPU collective | rank별 정상 통신/성능 | model convergence를 보장하지 않음 |
| ROCm Systems Profiler / Compute Profiler | timeline과 hardware counters | 원인 가설 검증 | instrumentation overhead |
| ROCm Optiq | 수집한 profiler data 시각화/분석 | system/kernel context 연결 | 자체로 새로운 측정의 근거가 되지 않음 |
| Device Metrics Exporter | 주기적 GPU/NIC telemetry | Prometheus-format metrics | 짧은 transient 누락 가능 |
| AMD GPU Operator | Kubernetes integration | scheduling labels, test runner, device lifecycle | physical silicon sign-off 대체 불가 |

## 2. ROCm Validation Suite: 실제 시험 module의 책임
공식 RVS 문서 [2][3]는 launcher가 configuration을 읽고 해당 module을 실행하는 구조를 설명한다. RVS는 ROCm-compatible environment에서 사용된다. 공개 documentation에는 1.6 및 1.7 표기가 함께 존재하므로 본 절은 1.7 module 설명과 1.6 master user guide를 명시적으로 구분한다. test level/threshold는 exact GPU 및 release configuration을 확인한다.

~~~mermaid
flowchart LR
 C["Approved product-specific config"] --> L["RVS launcher"]
 L --> Q["RCQT / GPUP"]
 L --> P["PEQT / PEBB / PBQT"]
 L --> M["BABEL / MEM"]
 L --> G["GST / IET / TST"]
 Q --> R["Per-module output"]
 P --> R
 M --> R
 G --> R
 R --> E["Raw log + manifest + acceptance decision"]
~~~

| Module | 주된 검증 | 판정 시 확인할 정보 |
|---|---|---|
| GPUP | GPU configuration/property 조회 | 실제 device identity, static capabilities |
| RCQT | ROCm component 및 platform configuration | 호환 version과 prerequisites |
| PEQT | PCIe link qualification | negotiated width/speed, device topology |
| PEBB | PCIe transfer benchmark | H2D/D2H, source/destination, transfer size |
| PBQT | peer-to-peer bandwidth qualification | 실제 GPU pair/path, direction |
| BABEL | device memory bandwidth | operation, dtype, working set, repetitions |
| MEM | GPU memory correctness patterns | tested range/size, pattern, error evidence |
| GST | compute stress 및 GEMM performance | target/config, observed throughput |
| IET | GPU power-related qualification | approved power envelope, telemetry |
| TST | thermal stress observation | junction/edge temperature 및 throttle status |

RVS 문서는 PULSE 같은 일부 test를 beta로 소개한다.[3] 제품별 승인된 power/cooling envelope, 전문 testbed, 운영자 허가 없이 높은 stress를 실행하는 것은 적절하지 않다. 이 문서에서는 실제 stress를 실행하거나 configuration을 변경하지 않는다.

### 2.1 Test level의 설계 철학
RVS 1.6 master user guide [4]는 level 1–5의 점진적 coverage를 설명한다. 정확한 module selection 및 duration은 GPU별 설정에 따른다.
| 단계 | 질문 |
|---|---|
| L1 Software readiness | ROCm installation이 정상인가? |
| L2 Basic hardware capability | link와 memory 및 interconnect 기본 기능이 동작하는가? |
| L3 Basic performance | bandwidth와 compute baseline을 만족하는가? |
| L4 Extended performance | 더 많은 data patterns 및 workload에서 재현되는가? |
| L5 Full stress | 승인된 조건의 충분한 검증 기간에 안정적인가? |

L5 하나를 실행하면 L1–4의 artifact, topology, software identity를 생략할 수 있다는 뜻은 아니다. 생산 환경에서는 workload availability, power budget, cooling 및 safety policy를 고려해 검증 window를 할당한다. 본 문서의 표는 공식 module 목적의 요약이며 실제 AMD 출하 threshold를 재현하지 않는다.

## 3. BabelStream과 memory bandwidth: 같은 GB/s라도 다른 의미
BabelStream은 STREAM 계열의 synthetic bandwidth test를 GPU에서 수행한다.[3][5] 예를 들어 FP32 1,000,000 elements를 처리하고 각 배열이 HBM에서 한 번씩 접근되었다는 이상적 산술:
| kernel | 연산 | ideal counted bytes/element |
|---|---|---:|
| Copy | A → B | 8 |
| Scale | scalar × A → B | 8 |
| Add | A+B → C | 12 |
| Triad | A+scalar×B → C | 12 |
| Dot | A×B reduction | 8 input, reduction overhead 별도 |

Triad의 가정 traffic 12 MB, elapsed=100 μs이면 120 GB/s. 실제 transaction, cache hit, write allocation, allocator alignment, dtype, operation count 및 profiler counter definition과 다를 수 있다. Benchmark counted bandwidth를 물리 bus traffic과 구분한다.
Working set이 cache에 들어갈 때는 HBM 성능을 대표하지 않을 수 있다. 테스트 array size, iteration, warmup, kernel timestamp definition과 driver/library version을 반드시 남긴다.

### 3.1 MEM test와 ECC의 차이
MEM module은 여러 data patterns를 사용해 정상적으로 할당된 device memory의 데이터 일치성을 확인한다. ECC corrected error counter와 software byte mismatch는 서로 다른 evidence다. ECC가 오류를 고쳤다면 application 결과가 정상일 수 있고, software mismatch는 race/algorithm 오류일 수도 있다. 패턴 PASS는 전체 HBM address range 또는 제조 결함 coverage의 완전한 증명이 아니다.

## 4. TransferBench: source, executor, destination을 구분해야 한다
TransferBench [6]는 SRC→EXE→DST triplet으로 memory transfer를 표현한다. 단일 source/destination이면 copy에 해당하고, 다중 source/destination은 element-wise sum 등 해당 정의에 맞는 operation을 수행한다. supported executor는 CPU, GPU compute(GFX), GPU DMA(SDMA), NIC RDMA이다. [7]의 RVS 1.7 문서는 TransferBench가 RVS에 포함된다고 설명한다.

~~~mermaid
flowchart LR
 S["SRC: CPU/GPU memory"] --> E["EXE: CPU / GFX / SDMA / NIC"]
 E --> D["DST: CPU/GPU memory"]
 T["Other concurrent triplets"] -. "compete for fabric / memory" .-> E
~~~

| question | 비교할 triplet의 개념 |
|---|---|
| CPU NUMA locality | local CPU memory vs remote CPU memory |
| H2D/D2H asymmetry | own pinned host buffers ↔ GPU memory |
| GPU pair connectivity | GPU0 memory → supported executor → GPU1 memory |
| engine difference | same SRC/DST with supported GFX vs SDMA executor |
| contention | single transfer vs simultaneous independent transfers |
| network path | authorized allocated cluster buffers and supported NIC transfer |

구체적 configuration/command syntax는 설치된 release와 승인된 SUT의 공식 guide를 따른다. 다른 사용자/tenant의 buffer나 임의 address에 접근하지 않는다.

### 4.1 병목 모델
가정 HBM path 1000 GB/s, interconnect 64 GB/s, PCIe path 32 GB/s를 순차적으로 지나는 동일 S bytes의 transfer는 simple pipeline의 steady-state 상한이 최소 대역폭 32 GB/s다. 각 stage가 완전히 overlap하지 않으면 time은 각 stage의 S/B 합과 fixed overhead를 포함한다. 예시 S=1 GB이면 순차 model 1/1000+1/64+1/32=47.875 ms. 이 수치는 특정 AMD 장치의 실제 data path가 아니다.
두 작업이 같은 64 GB/s bottleneck을 공유하고 각각 1 GB를 동시 전송하며 fair share를 가정하면 각 작업은 약 32 GB/s, completion 31.25 ms. 실제 arbiter와 traffic pattern에 따라 fairness는 달라진다.
방향별 throughput과 aggregate를 동시에 보되, 동일 byte를 여러 hop에서 중복해 application payload로 계산하지 않는다.

## 5. GPU Operator와 Kubernetes fleet
AMD GPU Operator 공개 문서 [8]는 node labeling, device metrics, Test Runner, Device Config Manager 등을 설명한다. 지원 Kubernetes/version/driver 조합을 확인해야 한다. GPU Operator가 physical resource를 자동 관리할 수 있다고 해도 hardware fault의 root cause를 자동으로 증명하는 것은 아니다.

~~~mermaid
flowchart TD
 K["Kubernetes control plane"] --> O["AMD GPU Operator"]
 O --> L["Node labels / device resource advertisement"]
 O --> T["Approved test runner"]
 O --> P["Device lifecycle/configuration"]
 N["AMD GPU node"] --> M["Device Metrics Exporter"]
 M --> R["Prometheus / monitoring backend"]
 T --> E["Test results / Kubernetes events"]
 R --> D["Fleet dashboard / alert triage"]
 E --> D
 D --> H["Human reviewed service / maintenance decision"]
~~~

Dynamic Resource Allocation, compute/memory partitions 등은 특정 driver, hardware 및 Kubernetes version에서 지원된다. live workload가 있는 장치의 partition/reset/reconfiguration을 임의로 수행하지 않는다. 검증은 승인된 maintenance window와 scheduling/ownership policy를 적용한다.

## 6. Device Metrics Exporter: telemetry를 정확히 읽기
공개 AMD Device Metrics Exporter 문서 [9]는 GPU/NIC metrics, 온도·사용률·메모리·전력·PCIe bandwidth, Kubernetes 및 Slurm integration을 설명한다. exact metric 이름, label, unit, support는 설치 version의 공식 metric list를 확인한다.

| metric 유형 | 예 | 분석 규칙 |
|---|---|---|
| Gauge | temperature, utilization, power | 현재 value; 시간 적분이나 평균은 별도 계산 |
| Counter | 누적 errors/bytes | 차분/rate; restart/reset 및 wrap 확인 |
| Histogram | latency buckets | cumulative bucket convention, quantile 한계 |
| Identity/labels | node, GPU UUID, partition | cardinality 및 device identity 관리 |

### 6.1 Counter reset을 오류 감소로 오해하지 않기
가상 누적 error counts: [4,7,9,1,3]. 9→1의 감소는 counter reset을 의심해야 한다. reset이 확인되었다고 가정할 때 관측된 increment 합은 (7−4)+(9−7)+1+(3−1)=8. reset 직전의 미관측 오류를 복원할 수 없으므로 이 값은 보수적으로 관측 가능한 증가량이지 실제 오류 전체의 보장이 아니다. reset 여부가 불명확하면 'HOLD: counter discontinuity'를 기록한다.
Prometheus query를 만들 때 process/node restart, counter wrap, label churn 및 collection gap을 고려한다.

### 6.2 Power integration과 energy efficiency
가상 100, 140, 120 W의 power sample이 t=[0,1,2] s에 있다면 trapezoidal integral은 (100+140)/2×1+(140+120)/2×1=250 J. 2 s 동안 500 valid output tokens이면 0.5 J/token. 측정 범위(GPU chip, card, node wall power)와 time alignment가 필요하다. 1 s sampling은 빠른 transient를 재현할 수 없다.
Host와 GPU timestamp가 다른 경우 time offset 및 uncertainty를 기록한다. application log와 device telemetry의 event를 단순히 같은 행 번호로 결합하지 않는다.

### 6.3 Fleet alert는 가설의 시작이다
| 관측 | 우선 확인 |
|---|---|
| 낮은 utilization | input/scheduler idle, communication wait, monitoring interval |
| high temperature | workload, ambient/cooling, sensor accuracy, throttling |
| bandwidth drop | topology, transfer direction/size, link status, contention |
| error increment | corrected/uncorrectable 구분, event time, known incident |
| node outlier | matched version/power policy, same test, sample repeatability |

동일 GPU 모델·firmware·configuration으로 cohort를 만들고 median/MAD 등 robust statistics를 참고한다. MAD가 0인 경우 arbitrary division을 하지 않는다. outlier를 곧바로 faulty GPU라고 지정하지 않고 raw evidence와 재현 확인 후 승인된 triage를 진행한다.

## 7. ROCm Optiq와 profiler data: 결과를 원인과 연결
ROCm Extra components [10]는 Optiq를 Systems Profiler 및 Compute Profiler에서 수집한 데이터를 통합해 분석하는 visualization 도구로 설명한다.
~~~mermaid
flowchart LR
 A["Application execution"] --> S["Systems profiler timeline"]
 A --> C["Compute profiler counters"]
 S --> O["Optiq / analysis"]
 C --> O
 O --> H["Hypothesis: launch / memory / compute / communication"]
 H --> R["Controlled change and independent repeat"]
~~~
실제 profiler version과 format compatibility를 확인한다. counter sampling, replay, instrumentation overhead가 workload를 변화시킬 수 있으므로 unprofiled acceptance baseline과 profiler run을 분리한다. 그래프를 해석할 때 time domain, concurrent stream 및 GPU rank의 identity를 표시한다.

## 8. Acceptance manifest와 결과 상태 머신
~~~mermaid
stateDiagram-v2
 [*] --> Planned
 Planned --> Running: verified environment
 Running --> PASS: all required gates met
 Running --> FAIL: confirmed requirement violation
 Running --> HOLD: missing or ambiguous evidence
 Running --> NA: unsupported with justification
 FAIL --> Archived: first failure preserved
 HOLD --> Archived
 PASS --> Archived
 NA --> Archived
~~~

요구사항이 없는 숫자를 임의로 threshold로 정하지 않는다. PASS의 조건은 tested scope와 acceptance rule가 명시되어 있고 필수 evidence가 완전하다는 것이다. device unavailable, missing telemetry, invalid input, unsupported metric은 FAIL 또는 PASS에 섞지 않는다. 기록을 보존한 후 정상적인 승인 범위에서 추가 시험의 계획을 결정한다.

| ID | objective | minimum evidence |
|---|---|---|
| ACC-01 | exact SUT identity | SKU, GPU UUID, node/PCIe topology |
| ACC-02 | software readiness | driver/ROCm/library versions, firmware |
| ACC-03 | memory correctness | test size, pattern, mismatch/counters |
| ACC-04 | memory performance | counted bytes, time, device, operation |
| ACC-05 | intra-node paths | source/executor/dest, direction |
| ACC-06 | cluster fabric | approved job topology, communication metric |
| ACC-07 | compute correctness | dtype, reference, quality tolerance |
| ACC-08 | application throughput | exact workload, latency distribution |
| ACC-09 | telemetry coverage | timestamp, unit, missing samples |
| ACC-10 | evidence integrity | raw logs, config and output hashes |

## 9. 로컬에서 할 수 있는 검증
[공통 로컬 모델](amd_system_models.py)은 counter reset을 명시적으로 처리하고 trapezoidal energy 계산, synthetic memory bandwidth, acceptance status 분류를 검사한다. 사용자의 AX7015B/STM32에서도 실제 device tool은 다르지만 **manifest → observation → checker → evidence archive**라는 구조는 동일하게 적용할 수 있다. 이번에는 AMD GPU/cluster, RVS, TransferBench 또는 Kubernetes deployment를 실행하지 않았다.

## 참고 자료
1. [AMD Instinct Customer Acceptance Guide](https://instinct.docs.amd.com/projects/system-acceptance/en/latest/index.html)
2. [ROCm Validation Suite documentation](https://rocm.docs.amd.com/projects/ROCmValidationSuite/en/latest/index.html)
3. [RVS 1.7 module descriptions](https://rocm.docs.amd.com/projects/ROCmValidationSuite/en/docs-1.7/features.html)
4. [RVS user guide — 1.6 master version](https://rocm.docs.amd.com/projects/ROCmValidationSuite/en/master/ug1main.html)
5. [ROCm AI ecosystem system health benchmarks](https://rocm.docs.amd.com/projects/ai-ecosystem/en/latest/system-setup/system-health-checks.html)
6. [TransferBench design and supported executors](https://rocm.docs.amd.com/projects/TransferBench/en/develop/what-is-transferbench.html)
7. [TransferBench in RVS 1.7](https://rocm.docs.amd.com/projects/ROCmValidationSuite/en/docs-1.7/transferbench.html)
8. [AMD GPU Operator overview](https://instinct.docs.amd.com/projects/gpu-operator/en/latest/overview.html)
9. [AMD Device Metrics Exporter](https://instinct.docs.amd.com/projects/device-metrics-exporter/en/main/)
10. [ROCm extra components / Optiq](https://rocm.docs.amd.com/en/latest/components/extras.html)

**Engineering conclusion:** 좋은 데이터센터 검증은 많은 stress를 가하는 것이 아니라 정상 조건의 계층별 기능·성능·오류 evidence를 수집하고, device에서 node, fabric, application으로 원인을 좁혀 가는 것이다.
