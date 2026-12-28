# AMD 기술 심화 14 — Cortex-R52, OpenAMP 2026.2, Zephyr, 실시간 시스템과 기능안전
> 조사일 2026-12-28. 공개 AMD 문서 및 일반 real-time engineering 기반 독립 리뷰. 실제 차량/로봇 제어, 안전 관련 actuator, 신규 실물 RPU 실행 없음. ASIL/SIL 목표와 완성 시스템의 인증은 다르다. 모든 예제는 안전한 교육용 local model이다.
> 선행: [Adaptive SoC](AMD_심화_02_AdaptiveSoC_PCIe.md), [C11 synchronization](AMD_심화_10_AMD64_SVM_uProf.md).

## 1. 최신 AMD Gen2의 application/real-time channel
AM026 v1.4(2026-05-29) [1][2], UG1304 [3], WP565(2025-12-18) [4][5]를 기반으로 한다.
| 축 | APU | RPU |
|---|---|---|
| 공개 최대 cores | Cortex-A78AE 8 | Cortex-R52 10 |
| 구성 | dual-core clusters | 최대 5 dual-core clusters |
| 목적 | application OS, high-level compute | real-time processing 및 determinism |
| memory | coherent system memory path | TCM/OCM 및 LPD interconnect |
| safety option | 지원 lockstep/split mode | 지원 lockstep/split mode |
R52는 Armv8-R 계열이며 해당 AMD RPU의 core/TCM 구성은 device별 datasheet를 따른다. 공개 AM026에는 core당 128 KB TCM, OCM RAM, LPD DMA, watchdog, GIC, memory/peripheral protection units 및 peripheral 기능이 설명된다. R52를 Cortex-M MCU나 Cortex-A Linux CPU와 같은 execution environment로 보지 않는다.

~~~mermaid
flowchart TD
 A["APU: Linux / application"] --> M["Shared message interface"]
 M <--> R["RPU: RTOS / deterministic processing"]
 R <--> T["TCM / OCM"]
 A <--> D["DDR / application memory"]
 M <--> S["Approved shared memory"]
 P["Platform management / supervision"] -.-> A
 P -.-> R
 R --> O["Bench output / simulation result"]
~~~
개념도이며 실제 protection region, IRQ route 및 memory map은 사용 중인 SoC에 따른다.

## 2. 실시간은 빠르다는 뜻이 아니다
Hard real-time은 정의된 deadline miss가 시스템 요구사항에 부합하지 않는 경우를 말하고 soft real-time은 일부 miss를 허용할 수 있다. 평균 throughput이 충분해도 deadline을 반복적으로 초과할 수 있다.
| 용어 | 의미 |
|---|---|
| Period T | task release 간 간격 |
| WCET C | 정의된 조건에서 worst-case execution time에 대한 보수적 상한 |
| Deadline D | release부터 완료까지 허용 시간 |
| Response time R | interference 및 blocking을 포함한 완료 지연 |
| Jitter | release/completion timing 변화 |
| Blocking B | 공유 자원, nonpreemptible section 등에 따른 대기 |

단순 utilization U=sum(Ci/Ti). 가상 periodic tasks: 1 ms/5 ms, 2 ms/10 ms, 4 ms/20 ms → U=.6. CPU 사용률 60%라는 모델은 모든 deadline을 자동 보장하지 않는다. fixed-priority scheduling, independent tasks, preemption, zero release jitter 등 가정을 확인한다.

### 2.1 Fixed-priority response-time analysis
이상화한 single-core fixed-priority preemptive 모델:
R_i^(k+1)=C_i+B_i+sum_{j in hp(i)} ceil(R_i^k/T_j)*C_j.
위 tasks를 짧은 period 순으로 높은 우선순위, B=0으로 가정하면 R1=1,R2=3,R3=8 ms로 수렴한다. D=T이면 모두 해당 모델에서는 feasible. lower-priority blocking, cache interference, IRQ, DMA, multicore bus, release jitter 및 actual WCET를 제외한다.
가상 C=4 ms task와 상위 task (C=2,T=5), D=5라면 response iteration 4→6이 되어 deadline을 초과한다. 평균 utilization 및 최대 observed duration만으로 hard deadline proof를 제공할 수 없다.
[공통 Python 코드](amd_edge_models.py)는 위 recurrence의 수렴/불가능 예제를 확인한다.

~~~mermaid
flowchart TD
 A["Requirement: period + deadline"] --> B["Conservative execution / blocking model"]
 B --> C["Response-time analysis"]
 C --> D{"All modeled deadlines met?"}
 D -->|No| E["Revise allocation / scheduling"]
 D -->|Yes| F["Instrumented controlled bench"]
 E --> B
 F --> G["Compare traces + unresolved assumptions"]
~~~

### 2.2 TCM, OCM, cache, DDR
TCM은 core에 밀접한 local memory로 deterministic access를 지원하는 구조다. ISR hot path, small control-state 및 critical code가 후보가 될 수 있다. 크기가 제한되어 있고 compiler/linker placement, reset initialization, ECC, software architecture가 필요하다.
OCM은 on-chip shared memory로 사용할 수 있지만 여러 initiator의 arbitration과 visibility 조건을 확인한다. DDR은 capacity에 유리하고 cache/memory controller의 variability가 있다. TCM을 쓴다는 사실만으로 instruction execution 전체의 worst-case latency가 확정되지 않는다.
| memory | 좋은 사용 예 | 검증 |
|---|---|---|
| TCM | bounded critical path | linker map, size, worst-case timing |
| OCM | small shared queues | ownership, arbitration, cache attributes |
| DDR | large images/models/logs | locality, refresh/interference, tail |
| PL local buffer | streaming datapath | capacity, backpressure, CDC |

## 3. OpenAMP 2026.2: 최신 문서의 핵심 변화
AMD UG1186 2026.2(2026-11-25) [6][7][8]은 APU와 RPU의 IPC를 지원하는 libmetal, OpenAMP, Linux kernel frameworks를 설명한다. 다음 migration 정보가 중요하다.
- 신규 Linux host design에서는 user-space OpenAMP를 권장하지 않고 kernel remoteproc/RPMsg/VirtIO 사용을 안내한다.
- user-space shared memory/device access에는 libmetal UIO workflow를 안내한다.
- ION 기반 libmetal 공유 메모리 API는 deprecated 상태다.
- EDF RPU OpenAMP firmware가 2026.2부터 FreeRTOS에서 Zephyr로 변경되었다. 모든 AMD RPU firmware나 모든 bare-metal/FreeRTOS 지원이 사라졌다는 뜻은 아니다.

### 3.1 구성 기술의 책임
| 구성 | 역할 |
|---|---|
| AMP | 서로 다른 core/OS domain이 독립적으로 실행되며 자원을 공유 |
| libmetal | I/O/shared memory/cache/IRQ에 대한 portable API |
| remoteproc | 지원되는 remote processor firmware lifecycle |
| resource table | firmware에 필요한 shared regions/vrings 등의 description |
| VirtIO | shared transport의 abstraction |
| vring | descriptor 및 ring 기반 data exchange |
| RPMsg | endpoint/message 중심 IPC |
| IPI/mailbox | peer notification |
| domain YAML | system-level domain 관계 및 구성 description |
2026.2 문서의 domain YAML/Lopper flow는 device tree, linker-related configuration 및 domain relations의 consistency를 지원하는 방향이다.[9] 정확한 생성 결과는 해당 platform build를 따른다.
~~~mermaid
flowchart LR
 H["Linux APU application"] --> K["Kernel RPMsg endpoint"]
 K --> V["VirtIO / vring in shared memory"]
 V --> R["OpenAMP on RPU"]
 R --> Z["Zephyr or supported firmware task"]
 K -. "IPI / mailbox" .-> R
 L["remoteproc lifecycle + resource description"] -.-> R
~~~
IPC의 목표는 데이터 전송뿐 아니라 lifecycle, memory ownership, completion 및 error behavior를 정의하는 것이다. 실제 hardware configuration 및 privileged access는 승인된 board reference 및 공식 API로 제한한다.

### 3.2 Message protocol의 correctness
교육용 application message fields: protocol_version, sequence, epoch, payload_length, timestamp, checksum, result_status. 이는 RPMsg의 실제 wire format이나 AMD resource table layout이 아니라 application-level protocol 예시다.
- Version: host/remote의 compatible schema 확인.
- Sequence: duplicate, missing, out-of-order message를 식별.
- Epoch: authorized remote restart 이후 이전 세션의 stale response와 구분.
- Length: parser가 기대한 message 크기인지 확인.
- Checksum: accidental corruption 감지. 암호학적 authentication을 보장하지 않는다.
- Deadline: request/response의 latency 및 stale output 처리 정책을 정의.

~~~mermaid
sequenceDiagram
 participant H as Host application
 participant T as Shared transport
 participant R as Remote worker
 H->>T: Valid request: epoch/seq/payload
 T->>R: Deliver under normal transport contract
 R->>R: Check version and compute reference task
 R->>T: Result for epoch/seq
 T->>H: Receive result
 H->>H: Verify data and lifecycle identity
~~~
DMA cache-coherency와 CPU language-level atomics는 다른 계약이다. RPMsg가 transport를 제공하더라도 custom application buffer lifetime, noncoherent mapping, cross-domain clock synchronization의 요구는 남는다.

## 4. Zephyr, FreeRTOS, Linux의 역할 구분
Linux는 complex application 및 driver ecosystem, Zephyr/FreeRTOS는 configurable real-time firmware를 위한 OS 선택지다. 어느 OS도 workload/port/configuration 검증 없이 deadline을 보장하지 않는다.
| 항목 | Linux | RTOS |
|---|---|---|
| scheduler 목표 | general-purpose fairness/throughput/real-time modes | configurable priority/deadline-oriented workloads |
| memory | virtual memory, dynamic allocation, page fault | embedded configuration, static allocation 가능 |
| startup | firmware + kernel + service | smaller firmware-specific lifecycle 가능 |
| ecosystem | filesystems, networking, userspace | deterministic tasks and embedded drivers |
| 검증 | p99, scheduling trace, resource use | WCET assumptions, IRQ latency, deadline |
Zephyr migration에서는 device tree, Kconfig, compiler, linker, board support 및 API behavior 변경을 추적한다. FreeRTOS를 Zephyr로 교체했다고 성능이 자동 개선되는 것은 아니다.

## 5. Split versus lockstep: reliability가 아닌 detection부터 이해하기
Lockstep은 redundant execution과 비교기를 사용해 일부 fault의 영향을 탐지하는 설계다. Split mode에서는 별도 cores로 독립 workload를 실행할 수 있다.
~~~mermaid
flowchart LR
 I["Same approved input"] --> A["Core A"]
 I --> B["Core B"]
 A --> C["Comparison / fault indication"]
 B --> C
 C --> S["System supervisory policy"]
~~~
AMD WP565 [4][5]는 Versal AI Edge Gen2의 application 및 real-time channel에서 lockstep mode의 ASIL D까지의 목표, split mode의 ASIL B를 소개한다. RPU lockstep에서 GIC, DMA, OCM controller도 lockstep 관련 기능을 제공한다고 설명하며 TRU(transaction redundancy unit)는 지원 DDR transaction의 redundancy/checking에 관여한다. 이 기능은 complete automotive system의 ISO 26262 certification을 대체하지 않는다.
- Lockstep은 common-mode design bug나 동일 잘못된 input을 자동으로 검출하지 못한다.
- Comparator 및 diagnostics 자체의 reliability와 coverage가 필요하다.
- Detection이 성공해도 system recovery/containment 및 안전 상태는 별도로 설계한다.
- ASIL은 hazard/risk 기반 automotive safety integrity classification이며 제품의 평균 failure rate나 전체 성능 등급이 아니다.

| 요구 | 검증 evidence |
|---|---|
| timing | justified WCET/response-time bounds, trace |
| isolation | approved own-domain configuration and evidence |
| detection | vendor-supported qualification results |
| recovery | authorized bench restart and lifecycle evidence |
| common-mode analysis | independent design review, requirements |
| safety claim | safety manual, system safety case, applicable assessment |
위험한 actuator/차량 시험, safety mechanism 비활성화, 임의 fault injection은 본 리뷰의 범위가 아니다.

## 6. Time synchronization와 timestamp
서로 다른 processor clock의 counter rate 및 epoch는 다를 수 있다. 동일 timestamp 숫자가 동일한 물리 시각이라는 가정은 금물이다. 가상 40 ppm rate difference에서 60 s 동안 drift=2.4 ms. 시간 동기화가 없는 camera/IPC/actuator timestamp는 causal analysis를 어렵게 만든다. 실제 보정과 calibration은 clock source와 platform 지원에 따른다.
Capture time, queue admission, dispatch, completion, verification time을 구분한다. 데이터가 언제 생성되었는지와 언제 수신되었는지 모두 중요하다. 지연 통계는 missing frames/requests를 포함한 denominator를 명시한다.

## 7. 향후 실습: 보유 보드로 안전한 모델 구현
| 보드 | 가능한 학습 목표 | AMD Gen2와의 차이 |
|---|---|---|
| STM32F767ZI | periodic task, IRQ timestamp, DMA ownership | Cortex-M7, R52 lockstep 아님 |
| Raspberry Pi 4 | host process, message lifecycle, log | Versal APU/RPU shared fabric 아님 |
| AX7015B | PS/PL stream, IRQ, shared buffer | R52/Gen2 OpenAMP deployment 아님 |
| ESP32 | sensor sequence and independent clock drift | separate MCU/link |
실제 연결과 firmware build를 이 보고서에서 수행하지 않았다. [C 실습](amd_edge_pipeline.c)은 오직 합성 frame의 sequence/checksum 및 arithmetic을 local process에서 검증한다. [Python](amd_edge_models.py)은 response-time analysis와 drift를 확인한다.

## 공식 자료
1. [AM026 RPU functional units](https://docs.amd.com/r/en-US/am026-versal-ai-edge-prime-gen2-trm/RPU-Functional-Units)
2. [AM026 Real-time processing unit](https://docs.amd.com/r/en-US/am026-versal-ai-edge-prime-gen2-trm/Real-time-Processing-Unit)
3. [UG1304 2026.1 RPU subsystem](https://docs.amd.com/r/en-US/ug1304-versal-acap-ssdg/RPU-Subsystem)
4. [WP565 functional safety support](https://docs.amd.com/r/en-US/wp565-automotive-fusa/Functional-Safety-Support)
5. [WP565 real-time channel](https://docs.amd.com/r/en-US/wp565-automotive-fusa/Real-time-Channel)
6. [UG1186 2026.2 Overview](https://docs.amd.com/r/en-US/ug1186-zynq-openamp-gsg/Overview)
7. [UG1186 2026.2 Key concepts](https://docs.amd.com/r/en-US/ug1186-zynq-openamp-gsg/Key-Concepts)
8. [UG1186 2026.2 Compatibility notes](https://docs.amd.com/r/en-US/ug1186-zynq-openamp-gsg/Compatibility-Notes)
9. [UG1186 2026.2 Domain relations](https://docs.amd.com/r/en-US/ug1186-zynq-openamp-gsg/Relations-domain-to-domain)

**결론:** application CPU와 real-time CPU의 분업은 제품의 timing, isolation, IPC 및 fault handling 요구에 대한 공동 설계 문제다. 실시간 OS, lockstep, TCM 또는 OpenAMP 중 어느 하나도 완성 시스템의 safety 및 correctness를 단독 보장하지 않는다.
