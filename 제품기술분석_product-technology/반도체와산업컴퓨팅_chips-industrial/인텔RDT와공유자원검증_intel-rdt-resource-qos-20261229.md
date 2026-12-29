# Intel 기술 리뷰 VII-A — Resource Director Technology, 공유 캐시·메모리 대역폭·QoS

기준일 2026-12-29. Intel 공개 RDT 소개와 Linux resctrl 문서를 근거로 한 독립 시스템 설계 검토다. 실제 Intel 사내 승인 문서나 물리 서버 시험이 아니다. 기존 CXL/NUMA 및 CPU 전력 관리 보고서와 달리 여러 workload가 같은 socket의 자원을 공유할 때의 성능 예측성과 검증에 집중한다.

## 1. 왜 CPU 사용률만으로 시스템을 판단할 수 없는가

두 workload가 별도 core를 사용해도 LLC, memory controller, DRAM channels, interconnect 및 power envelope를 공유할 수 있다. 한 작업이 CPU 사용률 100%라 해도 compute utilization이 높은지, memory stall로 시간을 보내는지는 다르다. 반대로 CPU 사용률이 낮은 지연 민감 서비스도 공유 자원 contention 때문에 tail latency가 악화될 수 있다.

Intel RDT [R1,R2]는 자원 모니터링과 할당 기능을 제공한다. CPU 모델별 지원 기능과 granularity가 다르며 모든 Core/Xeon에 전체 기능이 존재하지 않는다.

| 기능 | 의미 | 관측/제어 |
|---|---|---|
| CMT | Cache Monitoring Technology | LLC occupancy 관측 |
| CAT | Cache Allocation Technology | cache allocation eligibility 제어 |
| CDP | Code and Data Prioritization | 지원 환경의 code/data cache allocation 분리 |
| MBM | Memory Bandwidth Monitoring | 지원 event별 memory traffic 관측 |
| MBA | Memory Bandwidth Allocation | 간접적인 memory bandwidth 제어 |
| resctrl | Linux resource control filesystem | 지원 hardware 기능의 OS interface |

```mermaid
flowchart TD
  A[Latency-sensitive service] --> C[Core group A]
  B[Batch analytics] --> D[Core group B]
  C --> L[Shared LLC]
  D --> L
  L --> M[Memory controller and DRAM]
  R[RDT: monitor and allocate] -.-> L
  R -.-> M
  O[OS and orchestrator policy] --> R
```

기능 관계도이며 특정 CPU의 실제 cache slice 및 uncore topology가 아니다.

## 2. Cache allocation의 실제 의미

Set-associative cache는 set마다 여러 way를 제공한다. CAT은 지원 hardware에서 allocation 가능 ways를 class별로 지정하는 방식이다. way mask가 같으면 두 class가 해당 ways를 공유할 수 있다. 비중첩 mask는 allocation contention을 완화할 수 있지만 모든 접근의 물리적 격리 또는 보안 경계를 보장하지 않는다. Cache line의 기존 residency, shared data, 다른 cache 수준, memory fabric 및 hardware 동작은 별도 고려한다.

### 2.1 예시: mask와 용량 산술

MODEL: 32MiB LLC, 16 ways가 균일한 capacity를 대표한다고 가정. 각 way의 명목 capacity는 2MiB. Class A에 12 ways, B에 4 ways를 할당하면 24/8MiB의 allocation eligibility 모델이다. A의 working set이 20MiB일 때 A가 12 ways를 갖는 경우 유리할 수 있으나 set mapping, conflict misses, line sharing, associativity 및 cache topology에 따라 실제 hit rate는 달라진다.

| 가상 구성 | A ways | B ways | 해석 |
|---|---:|---:|---|
| shared all | 16 | 16 | 모든 ways를 공유 |
| partition | 12 | 4 | 비중첩 allocation masks |
| split equal | 8 | 8 | 균등 allocation eligibility |

Linux resctrl [R3]는 cache bit mask, minimum contiguous bits, sparse mask 지원 등 hardware별 조건을 제공한다. 실제 mask 설정은 관리자 승인과 제품 지원 범위에 따른다. 본 문서는 production 설정 변경 명령을 제공하지 않는다.

### 2.2 CLOS와 RMID를 구분한다

Class of Service(CLOS)는 allocation 정책을 구분하는 architectural identifier, Resource Monitoring ID(RMID)는 monitoring association에 쓰이는 identifier다. 업무 그룹별 정책과 관측을 매핑할 수 있지만 identifier 개수가 무한하지 않다. Monitoring resource의 reuse, group lifetime, stale value 및 측정 범위를 고려해야 한다. Cache occupancy는 hit ratio나 cache miss count와 같은 지표가 아니다.

## 3. MBM과 MBA: 측정값과 제어값의 차이

MBA는 직접 보장된 DRAM bandwidth reservation이 아니라 플랫폼에 따라 간접적이고 근사적인 제어 기능이다. Intel의 MBA 소개 [R2] 및 Linux resctrl 문서는 지원 hardware의 control granularity와 SMT sharing 등 제약을 설명한다. 50% 설정을 무조건 물리 메모리 최대 대역폭의 50%로 해석하지 않는다.

MBM bandwidth = byte counter delta / elapsed time. Counter width, wrap, event availability, counter domain을 확인한다. Total과 local event를 같은 의미로 합산하지 않는다. Linux interface는 hardware event를 OS에 노출하므로 unsupported/unavailable을 0으로 대체하면 안 된다.

MODEL: memory service capacity 100GB/s, A demand 30GB/s, B demand 90GB/s. 총 120GB/s 요구는 공급을 넘는다. B에 60GB/s의 이상적인 traffic bound를 가정하면 합계 요구 90GB/s가 되어 contention 완화의 기회가 생긴다. 실제 MBA 설정으로 B=60GB/s가 정확히 달성되는 것은 아니다.

## 4. 왜 tail latency를 반드시 함께 측정해야 하는가

M/M/1 toy model에서 service rate μ, arrival λ, 평균 응답 시간 W=1/(μ−λ). μ=100,000 requests/s일 때 λ=80,000이면 50us, λ=95,000이면 200us, λ=99,000이면 1ms. 동일 service capacity라도 이용률이 포화에 접근하면 queueing delay가 급격히 증가한다.

이 모델은 arrival/service exponential 및 steady-state assumptions를 전제로 하며 실제 CPU memory subsystem 모델이 아니다. RDT의 효과도 동일 demand, workload, placement와 반복 측정을 통해 비교해야 한다. 요청 지연의 p99가 개선되더라도 batch 작업이 지나치게 throttled 되거나 total goodput이 감소할 수 있다.

### 4.1 KPI 계약

| KPI | 비교 방법 |
|---|---|
| foreground p50/p95/p99 | 동일 arrival trace와 request definition |
| foreground goodput | deadline/정확도 기준 충족 처리량 |
| background progress | 완료 작업 수, starvation 여부 |
| LLC occupancy | monitoring group 및 cache domain |
| memory bandwidth | local/total event별 GB/s |
| CPU | affinity, utilization, stall evidence |
| energy | package와 wall scope 분리 |
| fairness | 요구사항에 따른 최소 진행률 |
| correctness | reference outputs |

## 5. NUMA와 SNC의 함정

LLC mask의 capacity 산술은 NUMA 및 Sub-NUMA Clustering(SNC)에 따라 해석이 달라질 수 있다. resctrl 문서는 SNC mode에서 L3 cache와 monitoring domain의 관계가 달라질 수 있음을 설명한다 [R3]. 플랫폼의 LLC sharing topology, NUMA nodes, memory placement를 먼저 관측한다. 단순히 모든 socket에서 동일 mask를 복사하는 것은 유효한 설계 검증이 아니다.

## 6. 실습용 합성 모델

별도 [VII 수치 검산 코드](intel-portfolio-vii-20261229-model.mjs)는 cache way의 명목 capacity, demand-capacity model, M/M/1 지연 및 percentile을 계산한다. 실제 resctrl mount, MSR write, production scheduler 변경, 타 workload 관측을 수행하지 않는다. 모델 목적은 자원 정책의 효과와 비용을 산술적으로 이해하는 것이다.

### 6.1 검증 시나리오 (18개, PROPOSED)

| ID | 시험 | 핵심 증거 |
|---|---|---|
| R01 | CPU support inventory | exact SKU, feature availability |
| R02 | topology | NUMA/LLC domain |
| R03 | counter semantics | unit, group, supported event |
| R04 | isolated A baseline | latency, goodput, correctness |
| R05 | isolated B baseline | throughput, memory BW |
| R06 | shared baseline | 동일 workload/arrival |
| R07 | supported CAT policy | actual applied policy and tail |
| R08 | capacity sensitivity | working-set sweep |
| R09 | cache shared data | reference output and performance |
| R10 | MBM telemetry | delta/range and timestamps |
| R11 | supported MBA policy | measured vs requested |
| R12 | SMT sharing | actual core topology |
| R13 | NUMA locality | same placement control |
| R14 | phase changes | policy response and stability |
| R15 | batch fairness | minimum progress |
| R16 | sustained load | energy/thermal/latency |
| R17 | policy rollback | approved baseline restoration |
| R18 | release | repeatability and evidence |

실제 RDT 지원 hardware에서 수행한 시험은 없다. 관리자 승인된 격리 환경에서만 OS policy 변경과 성능 실험을 수행해야 한다.

## 7. 설계 리드의 결론

RDT의 목적은 headline throughput 증가 하나가 아니라 workload consolidation과 service predictability의 균형이다. CPU scheduling, cache allocation, DRAM bandwidth, IO queues 및 power policy를 함께 최적화한다. 성능 정책은 보안 isolation을 대체하지 않으며 모든 하위 계층의 interference를 제거하는 기능도 아니다.

## 출처 (2026-12-29 확인)
- [R1 Intel RDT overview](https://www.intel.com/content/www/us/en/architecture-and-technology/resource-director-technology.html)
- [R2 Intel MBA architecture introduction](https://www.intel.com/content/www/us/en/developer/articles/technical/introduction-to-memory-bandwidth-allocation.html)
- [R3 Linux resctrl user interface](https://docs.kernel.org/filesystems/resctrl.html)
- [R4 Intel MBM overview](https://www.intel.com/content/www/us/en/developer/articles/technical/introduction-to-memory-bandwidth-monitoring.html)
- [R5 Intel supported processor families](https://www.intel.com/content/www/us/en/support/articles/000093676/processors/intel-xeon-processors.html)

위 계산의 모든 capacity 및 latency 예시는 가정이다. 최신 CPU별 정확한 CLOS/RMID 수, masks, event support와 actual measured QoS는 공개 개요만으로 확정하지 않는다.
