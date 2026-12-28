# Intel 기술 리뷰 VI-D — NVMe·VMD·VROC·Optane·persistent storage의 제품화와 검증

기준일 2026-12-28. Intel의 현재 CPU 플랫폼 기술과 종료 또는 외부 이관된 저장장치 사업을 분리하는 독립 엔지니어링 리뷰. 실제 SSD, Optane, RAID array, VMD controller에서 시험하지 않았다. 제시한 계산은 MODEL, 시험계획은 PROPOSED.

## 1. 제품 및 지원의 현재성

| 항목 | 확인된 상태 |
|---|---|
| VMD (Volume Management Device) | Intel CPU PCIe root-complex integrated controller 기능, SKU별 지원 |
| 기존 Intel VROC | 2025-11-17 Graid Technology가 고객 지원 담당 |
| VROC by Graid | Graid의 별도 제품, release 26.H2 Xeon 6 지원 문서 |
| Intel NAND 사업 | 2021-12-29 1차 매각, 2025-03-27 2차 매각 완료 |
| 과거 Intel NAND SSD | 2022-10-03부터 Solidigm 지원 |
| Optane | 2022 Q2 신규 개발 종료 결정 |
| Optane PMem 300 | 2023-01-31 취소, 4th Gen Xeon enablement 중단 |

근거 [S1–S7]. 과거 Intel VROC의 최대치와 Graid 26.H2의 지원 한계를 섞지 않는다. Intel VMD는 CPU 플랫폼 기능으로 남지만 VROC software의 개발·판매·지원은 별도 주체다. 기존 Optane 제품의 warranty/support는 개별 제품·판매 시점에 따르며 신규 Optane roadmap으로 해석하지 않는다.

## 2. NVMe의 controller/queue와 PCIe

NVMe는 nonvolatile storage에 대한 command 및 completion interface다. PCIe는 host-device 연결의 대표 transport이며 NAND는 storage media다. NVMe SSD가 반드시 NAND라는 뜻은 아니다(Optane NVMe SSD가 역사적 예). VMD는 CPU 측 PCIe storage domain 관리 및 platform integration을 지원하는 기능이다.

```mermaid
flowchart TD
  A[Application / filesystem] --> B[Block IO layer]
  B --> N[NVMe driver or supported RAID]
  N --> Q[Submission and completion queues]
  Q --> V[PCIe root complex / supported VMD domain]
  V --> C[SSD controller and firmware]
  C --> M[Storage media]
  C --> R[Health and completion telemetry]
```

개념도이며 Intel의 내부 VMD register map이 아니다. queue depth는 동시 outstanding IO를 나타내고 IOPS는 완료된 IO 수/시간이다. queue size가 커져도 실제 SSD/controller가 처리할 수 있는 rate와 latency는 제한된다.

### 2.1 IOPS, bandwidth, latency

MODEL: 4KiB random IO, 1M IOPS라면 payload bandwidth=4.096GB/s. 6M IOPS라면 24.576GB/s. block size가 128KiB이면 동일 IOPS를 유지할 수 있다고 가정하면 안 된다.

Little's Law L=λW. 1M IOPS와 평균 latency 100µs를 안정 상태에서 가정하면 평균 outstanding 100. p99를 계산하는 식이 아니다. benchmark에서는 queue depth, threads, block size, read/write mix, access distribution, active dataset, duration, completed IO, p50/p95/p99, failed IO를 보고한다.

| bottleneck | 가능한 증거 |
|---|---|
| PCIe lane/width | link inventory, transfer throughput |
| host processing | CPU time, interrupts, NUMA |
| SSD controller | queue and latency |
| media | write saturation, GC, thermal |
| filesystem | sync behavior, metadata, cache |
| array | parity/replication, degraded state |

PCIe Gen5 x4의 128b/130b encoding만 반영한 단방향 이론 상한은 약15.75GB/s. protocol overhead, controller, media, read/write asymmetry 및 thermal limit를 반영하면 실제는 낮을 수 있다.

## 3. VMD와 VROC의 설계 선택

Intel VROC 공개 제품 설명 [S1]은 별도 RAID HBA 없이 CPU PCIe root complex의 VMD 기능을 이용하는 구성을 설명한다. Graid 26.H2 자료 [S2–S4]는 Xeon 6 reference platform, 직접 연결 또는 switch topology, Linux/Windows 및 관리 interface를 설명한다. OEM support와 라이선스, exact SKU를 확인한다.

| 항목 | HBA RAID | CPU/VMD + software RAID |
|---|---|---|
| data path | controller card를 경유 | 지원 CPU PCIe path |
| processing | HBA controller 중심 | host/software 및 platform feature |
| overhead | card latency/power 가능 | host CPU 및 memory usage |
| management | HBA-specific stack | firmware/OS/vendor support |
| boot | supported firmware config | supported boot domain |
| failure handling | controller/drive recovery | software + device lifecycle |

26.H2 문서의 제한에는 VMD domain별 직접 연결 4개, switch 연결 시 최대 24개 등의 조건이 있다. 전체 platform의 최대 96 NVMe와 boot volume의 단일 domain 요구는 해당 release의 지원 구성에 한정된다. 모든 motherboard의 slot 수나 boot 가능성을 보장하지 않는다. 기존 Intel 자료의 48 NVMe와 충돌처럼 보이지만 product/version이 다르다.

### 3.1 RAID level의 arithmetic

| RAID | 동일 용량 N개 drive의 이상 usable capacity | 기본 의미 |
|---|---|---|
| 0 | N×C | striping, redundancy 없음 |
| 1 | C (2-drive mirror) | mirror |
| 5 | (N−1)×C | single parity |
| 10 | (N/2)×C (짝수) | striped mirrors |

MODEL: 8×4TB이면 RAID0 32TB, RAID5 28TB, RAID10 16TB. metadata, spare, formatted capacity, rebuild space 제외. RAID0은 일부 drive 오류만으로 array data가 손실될 수 있다. RAID는 backup이 아니다. RAID10 tolerance는 실패한 drive pair에 의존한다.

Parity update의 일반적인 small random write는 이전 data/parity를 읽고 새 data/parity를 쓰는 read-modify-write 비용이 발생할 수 있다. full-stripe write와 cache, controller/software 정책에 따라 다르므로 항상 4배 write penalty라고 단정하지 않는다.

### 3.2 Rebuild time과 reliability

MODEL: 4TB data를 100MB/s effective rate로 처리하면 40,000s≈11.11h. 200MB/s라면 5.56h. 실제 rebuild는 array level, drive occupancy, write contention, throttling, other drive health, checksum 및 verification에 의존한다. 이 동안 service goodput 및 latency와 redundancy 상태가 달라질 수 있다.

Rebuild 및 hot-plug 검증은 소유한 격리된 spare test array와 verified backup에서 vendor-approved procedure를 사용하는 별도 계획이다. 실사용 disk의 RAID 구성 변경, format, destructive IO 또는 drive 제거를 직접 실행하지 않는다.

## 4. Optane와 CXL: 동일한 기술이 아니다

Optane 제품에는 NVMe SSD와 memory bus에 연결되는 Persistent Memory가 있었다. PMem과 SSD의 access semantics 및 latency path가 다르다. Intel은 300 Series를 취소했고 CXL 기반 tiered-memory 발전을 지원하겠다고 밝혔다 [S5,S6]. CXL은 interconnect protocol이며 그 뒤의 memory media가 volatile인지 persistent인지는 device 및 platform semantics에 달려 있다.

```mermaid
flowchart LR
  P[CPU application] --> D[DRAM memory path]
  P --> M[Historical Optane PMem path]
  P --> S[NVMe storage path]
  P --> C[Supported CXL memory path]
```

이 도식은 기술 분류다. 네 경로가 같은 CPU에 모두 지원된다는 뜻이 아니다. CXL 용량 확장 제품을 자동으로 Optane persistent memory의 대체품이라고 부르지 않는다.

Persistence는 power loss 이후 요구된 data가 남는 성질이다. crash consistency는 재시작 시 data structure와 metadata가 일관된 상태를 갖는 성질이다. durable media가 있다고 application의 write ordering 또는 transaction atomicity가 자동으로 보장되지는 않는다. OS filesystem semantics, flush/sync, device power-loss protection 및 application recovery contract가 모두 필요하다.

### 4.1 Endurance와 write amplification

MODEL: host writes 2TB/day, write amplification 1.5라면 media writes 3TB/day. 365일이면 1,095TB media writes. advertised TBW 또는 DWPD의 정의가 host writes인지 다른 조건인지 vendor spec을 확인한다. media writes와 host TBW를 직접 대조하면 잘못될 수 있다. 실제 SSD의 wear counters, temperature, over-provisioning, workload type, data retention을 기록한다.

## 5. Storage qualification matrix

| ID | 대상 | evidence |
|---|---|---|
| S01 | CPU/VMD feature inventory | exact SKU, support docs |
| S02 | PCIe link | width/speed, approved topology |
| S03 | drive identity | part number, firmware, ownership |
| S04 | NVMe capability | supported command/features |
| S05 | sequential read | valid payload and BW |
| S06 | random read | completed IOPS and tail |
| S07 | write workload | isolated scratch device only, approved workload |
| S08 | data integrity | independent checksum |
| S09 | NUMA / IO locality | same workload and placement |
| S10 | supported RAID capacity | actual usable bytes |
| S11 | healthy array latency | distributions and CPU time |
| S12 | degraded/rebuild | isolated simulation or approved spare system |
| S13 | durability | documented persistence semantics and approved QA |
| S14 | power loss recovery | approved simulator or vendor test procedure |
| S15 | thermal sustained state | temps, throttle, error counters |
| S16 | backup restore | independently verified copy |
| S17 | firmware compatibility | signed approved artifacts and support |
| S18 | release | versions, failures and warranty/support owner |

모두 PROPOSED. 실제 RAID array, SSD benchmark, drive health capture 및 fault injection을 수행하지 않았다. 저장장치에서 integrity와 recovery가 성능보다 우선하는 이유는 user data의 복구 불가능한 손실 가능성 때문이다.

## 출처
- [S1 Intel VROC product overview](https://www.intel.com/content/www/us/en/software/virtual-raid-on-cpu-vroc.html)
- [S2 Intel VROC support transition 2025-11-17](https://www.intel.com/content/www/us/en/support/articles/000102186/technologies/memory-and-storage/datacenter-storage-solutions.html)
- [S3 Graid VROC overview 2026-08-28](https://docs.graidtech.com/graid-vroc-xeon/overview/)
- [S4 Graid 26.H2 hardware configurations](https://docs.graidtech.com/graid-vroc-xeon/product-information/hardware-configurations/)
- [S5 Intel Optane business update](https://www.intel.com/content/www/us/en/support/articles/000091826/memory-and-storage.html)
- [S6 Intel Optane PMem 300 cancellation, reviewed 2026-07-02](https://www.intel.com/content/www/us/en/support/articles/000093792/memory-and-storage.html)
- [S7 Intel Q3 2026 SEC filing, NAND disposal](https://www.sec.gov/Archives/edgar/data/50863/000005086326000191/intc-20260926.htm)
- [S8 Intel NAND SSD customer support transition](https://www.intel.com/content/www/us/en/support/articles/000099901/technologies/memory-and-storage.html)

확인일 2026-12-28. 공개된 지원 상태는 향후 바뀔 수 있다. 실제 system BOM, warranty 및 firmware compatibility는 해당 공급사 확인이 필요하다.
