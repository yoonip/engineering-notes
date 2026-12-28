# Intel 기술 리뷰 V-A — MRDIMM·CXL Flat Memory Mode·UPI·MLC

2026-12-28 기준. 공개 제품 및 지원 자료에 기반한 독립 설계 리뷰다. 실제 서버의 측정값이 아닌 경우 MODEL이라고 표시한다. 기존 Xeon 6+ 및 Diamond Rapids 리뷰에 이어 memory subsystem을 집중적으로 다룬다.

## 1. 최신 공개 근거와 제품별 제약

| 기술 | 확인된 내용 | 주의 |
|---|---|---|
| Xeon 6/6+ Flat Memory Mode | 2026-06-01 검토된 지원 문서에서 CXL Type-3와 hardware-managed tiering 설명 | OEM BIOS와 지원 장치 필요 |
| MLC 3.13 | 2026-08-18 갱신 | NUMA, cache, DRAM latency/BW 측정 도구 |
| 8000 MT/s RDIMM | select Xeon 6700P SKU, BIOS update를 통한 지원 계획 [M4] | 실제 GA BIOS 및 SKU 확인 필요 |
| Gen2 MRDIMM | Xeon 6900P 최대 8800 MT/s 지원 계획, 2027 Q1 [M4] | 기존 8800 MT/s MRDIMM과 Gen2 계획을 구분 |
| UPI 2.0 | Xeon 6 최대 24 GT/s [M5] | lane/link 수, encoding, topology와 payload BW 별도 |

지원 문서의 날짜와 실제 제품 출시일을 구분한다. [M6] Xeon 6776P ARK는 8 channels, DDR5-6400, MRDIMM-8800의 memory type 항목과 maximum memory speed 8000 MT/s를 함께 기재한다. 이처럼 family의 명목값과 실제 SKU 표기를 그대로 구분하고, 정확한 구성은 OEM QVL 및 BIOS 지원 자료로 확인해야 한다. 모순처럼 보이는 필드를 임의로 정정하지 않는다.

## 2. DRAM의 구성: channel, rank, bank, burst

```mermaid
flowchart TD
  C[CPU cores] --> L[Cache hierarchy]
  L --> F[Coherent fabric]
  F --> MC[Memory controller]
  MC --> CH[Independent DDR channels]
  CH --> D[DIMM / ranks]
  D --> B[Banks and row buffers]
```

Memory channel은 controller의 독립 데이터 경로, DIMM은 모듈, rank는 함께 선택되는 DRAM device group, bank는 내부 독립 접근 구조다. 동일 용량이라도 채널 수·rank·bank parallelism, row locality, read/write turnaround, refresh, controller scheduling에 따라 실효 성능이 달라진다.

DDR5 DIMM은 두 sub-channel 구조를 활용할 수 있다. 아래 식에서 channel당 64 data bits는 두 sub-channel을 합한 예시 폭이며 ECC bits를 payload에 더하지 않는다.

BW(GB/s) = channel_count × data_bits/8 × MT/s ÷ 1000.

| MODEL, 64-bit payload/channel | 8 channels | 12 channels |
|---|---:|---:|
| 6400 MT/s | 409.6 | 614.4 |
| 8000 MT/s | 512.0 | 768.0 |
| 8800 MT/s | 563.2 | 844.8 |

모든 조합을 특정 Xeon이 지원한다는 의미가 아니다. ECC, channel population, 1DPC/2DPC, firmware, signal integrity 및 vendor QVL을 먼저 확인한다.

CAS latency의 간단한 산술: CL cycles × (2000/MT/s) ns. 6400 MT/s CL46 예시 14.375ns, 8800 MT/s CL64 예시 14.545ns. 실제 timing parameter가 아니라 명목 BW 증가가 first-word latency 감소를 보장하지 않는다는 예제. tRCD/tRP, queue, cache/coherence/fabric이 추가된다.

## 3. RDIMM과 MRDIMM

RDIMM은 command/address/control 신호를 register로 buffering하여 모듈 loading과 신호 품질을 관리한다. MRDIMM은 multiplexed rank 접근과 buffer를 활용하여 host interface의 전송률을 높이는 방향이다. [M7]의 MCR/MRDIMM 설명과 [M5]의 제품 family 최대치를 참고한다. 모듈의 rank 내부 대역폭을 단순 합산해 CPU payload BW를 두 배로 계산하지 않는다.

```mermaid
flowchart LR
  H[Host memory controller] <--> B[MRDIMM buffering / multiplexing]
  B <--> R0[Rank group A]
  B <--> R1[Rank group B]
```

| 설계 질문 | 필요한 근거 |
|---|---|
| 데이터 전송률 | controller와 DIMM 모두 지원, training report |
| loading | population 및 board topology별 qualification |
| read latency | idle/loaded latency distribution |
| write/read mixing | turnaround 영향, 실효 BW |
| 전력 및 열 | DIMM sensor, airflow, regulator |
| reliability | ECC 및 platform RAS telemetry |
| capacity | module density, rank count, firmware support |

## 4. UPI: 소켓 간 데이터 이동

Intel UPI는 CPU 소켓 간 coherent interconnect다. CPU가 다른 소켓에 물리적으로 연결된 DRAM을 접근하면 remote path가 포함될 수 있다. cache-to-cache transfer도 발생한다. UPI 2.0의 24GT/s는 물리 전송 단위이며 link payload GB/s와 동일하지 않다.

```mermaid
flowchart LR
  A[Socket 0 cores/cache] <--> U[UPI links]
  U <--> B[Socket 1 cores/cache]
  A <--> M0[Local DRAM 0]
  B <--> M1[Local DRAM 1]
```

MODEL: local 90ns, remote 150ns의 두 latency 가정. remote fraction r이면 단순 평균 L=90(1-r)+150r. r=0.1→96ns, r=0.5→120ns. 실제 cache hit 및 overlap, contention, tail 분포가 빠져 있다. NUMA-aware allocation이 항상 application speed를 높인다고 결론내리지 않는다. first-touch, scheduler, IRQ placement, memory policy, process/VM topology와 workload를 함께 기록한다.

## 5. CXL Type-3와 Flat Memory Mode

[M1]은 Xeon 6/6+의 Flat Memory Mode에서 CPU-attached DRAM과 CXL memory를 하나의 주소 공간으로 제시하고 processor hardware가 placement를 관리한다고 설명한다. 기본 CXL mode에서는 별도 NUMA node로 나타날 수 있다. 이 mode는 inclusive cache처럼 동일 data를 두 tier에 복제하는 모델이 아니다.

```mermaid
flowchart TD
  A[Application / OS unified memory] --> H[Hardware-managed placement]
  H --> N[Near DRAM]
  H --> F[Far CXL memory]
  N <--> F
```

그림은 기능 개념도이지 Intel 내부 migration policy의 구현도가 아니다. 실제 hotness tracking, migration granularity, metadata, policies, latency penalty는 공개 범위 이상 단정하지 않는다.

### 5.1 평균보다 tail이 중요

MODEL: near 100ns, far 250ns 고정 지연, near access fraction h.
E[L]=100h+250(1-h).
- h=0.50 → 175ns.
- h=0.90 → 115ns.
- h=0.98 → 103ns.

그러나 98% near여도 이 단순 모델의 p99는 250ns다. 실제 distribution에는 migration, queue, NUMA, cache hit, link traffic 및 software behavior가 포함되므로 이는 계산 예제일 뿐이다.

### 5.2 Capacity vs bandwidth vs latency

CXL memory를 추가하면 capacity pressure와 swapping을 줄일 수 있지만, 모든 memory access의 latency가 DRAM만큼 낮아지는 것은 아니다. memory-bound random-access workload, sequential scan, phase-changing hot set, large database, tail-sensitive service를 구별한다.

MODEL: DDR 400GB/s, CXL effective 40GB/s 가정. access bytes의 10%가 far이고 두 tier가 이상적으로 독립 병렬 처리하면 총 BW 상한 min(400/0.9,40/0.1)=400GB/s. far 비율 50%라면 min(800,80)=80GB/s. 실제 hardware placement와 migration 비용 및 latency가 추가된다.

## 6. Intel MLC 3.13 및 실험 계획

[M2,M3]은 MLC가 cache/memory latency, bandwidth, load-dependent latency와 NUMA 관계를 측정한다고 설명한다. 다운로드 버전은 실행 전 공식 페이지에서 확인한다. 측정은 소유/승인된 lab에서만 실행하며 production server의 동시 workload에 영향이 없는 시간대를 사용한다.

읽기 전용 inventory 예: lscpu, numactl --hardware, lspci. Intel 지원 문서 [M8]는 MLC의 --memory_bandwidth_scan을 설명한다. 장치 및 OS 권한, 명령 옵션은 해당 릴리스 readme를 확인한다. CXL region 생성/삭제나 memory online/offline은 destructive risk가 있어 본 문서에서는 실행하지 않는다.

시험 전 기록: CPU SKU, BIOS, microcode, DIMM part number/slot, memory rate, channel population, NUMA topology, CXL Type-3 firmware, kernel, MLC version, ambient, power mode, workload hash.

| ID | 조건 | 수집 증거 |
|---|---|---|
| M01 | DRAM baseline | idle/loaded latency, read/write BW |
| M02 | local/remote NUMA | matrix and affinity |
| M03 | working-set sweep | cache vs DRAM transition |
| M04 | channel population | supported config, BW/core |
| M05 | supported MRDIMM/RDIMM | capacity, speed, latency, energy |
| M06 | default CXL mode | separate memory nodes and inventory |
| M07 | Flat Memory Mode | combined capacity and vendor support |
| M08 | near/far comparison | controlled placement where exposed |
| M09 | hot-set transitions | convergence, throughput, p99 |
| M10 | large workload | no swapping confound, correctness |
| M11 | concurrent CPU/GPU/DMA | BW sharing, workload output |
| M12 | memory error telemetry | corrected/uncorrected logs |
| M13 | power and thermal | DIMM temperature, wall energy |
| M14 | restart and inventory | expected capacity and data policy |
| M15 | endurance | repeatable results and failure records |

모두 PROPOSED. 실제 MLC를 Intel server에서 실행하지 않았다.

## 7. 설계 승인 결론

MRDIMM은 bandwidth, CXL tiering은 capacity/locality, UPI는 coherency 및 inter-socket data movement라는 서로 다른 문제를 해결한다. 최적 선택은 workload의 capacity miss, BW saturation, tail latency, power, DIMM cost와 qualification coverage를 함께 측정한 뒤 결정한다. 제품별 memory support가 확인되기 전 구매 구성이나 내부 성능을 확정하지 않는다.

## 출처
- [M1 Intel Flat Memory Mode](https://www.intel.com/content/www/us/en/support/articles/000102525/processors/intel-xeon-processors.html)
- [M2 Intel Memory Latency Checker 3.13](https://www.intel.com/content/www/us/en/developer/articles/tool/intelr-memory-latency-checker.html)
- [M3 MLC download](https://www.intel.com/content/www/us/en/download/736633/intel-memory-latency-checker-intel-mlc.html)
- [M4 Intel memory bandwidth roadmap](https://www.intel.com/content/www/us/en/newsroom/opinion/artificial-intelligence/memory-bandwidth-may-be-most-overlooked-ai-performance-metric.html)
- [M5 Xeon 6 product brief](https://www.intel.com/content/www/us/en/products/docs/xeon-6-product-brief.html)
- [M6 Xeon 6776P ARK](https://www.intel.com/content/www/us/en/products/sku/243691/intel-xeon-6776p-processor-336m-cache-2-30-ghz/specifications.html)
- [M7 MCR DIMM support article](https://www.intel.com/content/www/us/en/support/articles/000098737/processors/intel-xeon-processors.html)
- [M8 CXL memory bandwidth scan](https://www.intel.com/content/www/us/en/support/articles/000100115/processors/intel-xeon-processors.html)
