# AMD 기술 심화 3 — DPU · RDMA · Confidential Computing · RAS · 전력과 신뢰성
> 2026-12-28 공개 자료 기반 독립 기술 리뷰. AMD 내부 설계나 직원 의견으로 가장하지 않는다. 제품의 정상 동작·방어·신뢰성 검증에 초점을 둔다. 실제 AMD GPU/DPU/EPYC 시스템의 신규 실측은 하지 않았다.
> [심화 1](AMD_심화_01_CPU_Chiplet_GPU_NPU.md) · [심화 2](AMD_심화_02_AdaptiveSoC_PCIe.md) · [12월 발표 리뷰](AMD_2026-12-28_기술리더십리뷰.md)

## 1. 데이터센터가 하나의 분산 컴퓨터가 된 이유

대규모 AI 서비스는 한 개 GPU의 연산 외에 request ingress, storage retrieval, CPU preprocessing, accelerator memory, gradient/activation collective, telemetry 및 failure recovery에 의존한다. Pensando DPU와 AI NIC는 각각 infrastructure offload 및 accelerator 통신을 효율화하는 기술이다. 구분은 일반적인 설계 목표이고 실제 제품 배치에 따라 역할이 겹칠 수 있다.

~~~mermaid
flowchart TD
 U["User / service ingress"] --> D["Front-end DPU: infrastructure processing"]
 D --> C["Host CPU / service runtime"]
 C --> G["GPU cluster"]
 G <--> F["Scale-up fabric"]
 F <--> N["Back-end AI NIC"]
 N <--> E["Scale-out Ethernet fabric"]
 E <--> G2["Other compute nodes"]
 D <--> S["Storage / service network"]
 M["Management / telemetry / trust policy"] -.-> D
 M -.-> N
 M -.-> C
~~~

공개 AMD 자료 [1][2][3]에서 Salina DPU 및 Pollara 400 AI NIC는 2024년에 소개되었고 이후 데이터센터 네트워크 전략의 일부로 이어진다. 2024년 발표 당시 sampling/availability 계획을 현재 모든 SKU의 인도 가능성으로 혼용하지 않는다.

| 기능 | 일반 NIC | DPU | AI NIC |
|---|---|---|---|
| 기본 네트워크 송수신 | O | O | O |
| infrastructure offload | 일부 | 주된 목표 | 구현별 |
| packet pipeline programmability | 구현별 | P4 지원 제품 | P4 지원 제품 |
| GPU collective 최적화 | 일반 전송 | 구현별 | 주된 목표 |
| 검증 지표 | goodput, PPS, error | offload, p99, isolation | collective time, straggler, recovery |

## 2. P4와 Pensando: 제어 경로와 packet datapath

P4는 programmable packet-processing pipeline의 parser, match-action 및 deparser 동작을 표현하는 언어이다. P4 자체가 일반적인 CPU 프로그램의 모든 기능을 대체하는 것은 아니다. target architecture의 table capacity, supported actions, stateful memory 및 metadata 제약을 따른다.

~~~mermaid
flowchart LR
 P["Ingress packet"] --> A["Parse headers"]
 A --> T["Match-action stage(s)"]
 T --> Q["Queue / scheduling"]
 Q --> D["Deparse + egress"]
 C["Control plane: approved rules/config"] -.-> T
 M["Counters / telemetry"] -.-> C
~~~

AMD의 Salina DPU 공개 페이지 [1]는 P4 programmable 및 low-latency/jitter 최적화를 소개한다. AMD의 2024년 발표 [3]는 400G급 Salina 및 Pollara의 AI networking 목표를 구분했다. 실제로 어느 offload가 지원되는지는 firmware/software release와 OEM 통합을 확인한다.

### 2.1 Packet rate vs bandwidth
가상 Ethernet 계산에서 64-byte frame, 8 bytes preamble/SFD, 12 bytes interframe gap을 포함한 wire occupancy는 84 bytes. 400 Gbit/s / (84×8) ≈ 595.24 Mpps. 1518-byte frame +20 bytes overhead에서는 32.51 Mpps. FEC 및 framing의 정확한 물리 계층 모델, VLAN, payload, TCP/IP overhead는 생략했다. 400G line-rate가 모든 크기의 frame을 동일하게 처리한다는 의미는 아니다.

| workload | 병목 예상 | 관측 지표 |
|---|---|---|
| 작은 packet 다수 | PPS, parser/queue, host interrupt | packet/s, drop, cycles |
| 큰 순차 stream | link throughput, DMA, memory | application goodput |
| burst/in-cast | buffer/queue congestion | p99, queue depth, retransmit |
| flow churn | control plane update, table capacity | rule install latency, counters |

## 3. RDMA와 AI NIC: 메모리 전송의 경계

RDMA(Remote Direct Memory Access)는 지원 NIC 및 driver/runtime을 통해 원격 시스템의 등록된 memory에 접근하는 전송 방식이다. CPU를 완전히 사용하지 않는다는 뜻이 아니다. buffer registration, protection domain, queue creation, memory lifetime, completion handling에는 host/software가 관여한다. 허가된 memory region과 권한 검증은 정상 시스템의 중요한 안전 조건이다.

~~~mermaid
sequenceDiagram
 participant A as Application A
 participant N as NIC A
 participant R as NIC B
 participant B as Application B
 A->>N: Register authorized buffers / submit work
 N->>R: Data transport
 R->>R: Validate approved memory/operation
 R-->>N: Transport completion as defined
 N-->>A: Completion queue event
 B->>B: Consume only under defined synchronization
~~~

RDMA read/write/send semantics, local completion과 remote visibility, remote application의 데이터 준비 확인은 서로 다르다. transport completion만 보고 다른 CPU가 해당 buffer를 안전하게 읽을 수 있다고 단정하지 않는다. 실제 API는 지원 verbs/provider의 memory and ordering contract를 따른다.

### 3.1 Pollara와 Ethernet scale-out
AMD AI NIC [2]의 공개 기능에는 P4 기반 protocol flexibility, packet spray, out-of-order packet 처리 및 in-order message delivery, selective retransmission, path-aware congestion control, rapid fault detection 등이 포함된다. MetaRoCE, MRC 등의 지원 여부는 실제 제품/firmware/클러스터 구성을 확인한다. UEC-ready라는 마케팅 표현과 특정 사양 버전의 적합성 시험은 구별한다.

- Packet spray: 여러 경로에 traffic을 분산하여 link imbalance를 줄일 수 있지만 packet reorder를 다뤄야 한다.
- Out-of-order reception: 도착 순서와 message delivery 순서를 분리한다. reorder buffer capacity와 head-of-line 영향도 검토한다.
- Selective retransmission: 손실된 부분 중심의 재전송으로 비용을 줄일 수 있다. 실제 loss recovery time과 correctness는 transport 구현별이다.
- Congestion control: queue buildup, incast, flow fairness, rate adaptation을 함께 고려한다.
- Fault detection: link/peer failure와 congestion을 구분해야 하며 job-level recovery는 collective/runtime/scheduler가 함께 처리한다.

### 3.2 Queueing과 BDP
BDP = bandwidth×RTT. 예시 400 Gbit/s, RTT 10 us → 500,000 bytes = 0.5 MB. 이는 RTT 동안 링크를 채우는 in-flight data 양의 단순 모델이며 실제 send queue depth나 buffer 설정값이 아니다. transport credit, message size, multiplexed flow 및 topology가 영향.

Little's law L=λW는 안정된 정상 상태의 평균 관계다. 요청 도착률 100,000/s, 평균 체류 100 us라면 평균 10개 in flight. tail latency는 이 식으로 구할 수 없다. λ가 service capacity에 근접하면 평균과 tail이 크게 악화될 수 있다.

### 3.3 Collective 검증
| 시험 | 통제 조건 | evidence |
|---|---|---|
| P2P matrix | node/NUMA/link binding | pair별 BW/latency |
| all-reduce | ranks, message size, dtype | operation time, scaling efficiency |
| all-to-all | equal vs skew distribution | worst rank, queue |
| incast | flow count, burst schedule | goodput/p99, loss |
| approved failover test | vendor-approved testbed | detection/recovery, exact data |
| long training job | checkpoint, software manifest | successful steps, restarts |

AMD [2]의 기능 주장을 실제 클러스터의 SLO로 변환하는 것이 목표다. 단일 링크 throughput보다 training step time과 GPU idle time, successful job goodput이 최종 제품 성능이다. 네트워크 설정을 승인 없이 변경하거나 third-party 환경을 시험하지 않는다.

## 4. PCIe·CXL·RDMA·Infinity Fabric의 서로 다른 계약
| 연결 | 범위 | 주요 계약 |
|---|---|---|
| PCIe | host-device | MMIO, DMA transaction, link recovery |
| CXL.io | device discovery/control | PCIe 계열 I/O semantics |
| CXL.cache | 지원 device-host memory | coherence contract |
| CXL.mem | host-device memory | memory access semantics |
| Infinity Fabric | AMD 제품별 내부/가속기 연결 | product-specific topology/coherence |
| UALink | accelerator scale-up | 지원 specification/device contract |
| RDMA over Ethernet | system/network 간 | remote transfer + memory registration |
| AXI | SoC 내부 IP | channels, handshake, ordering |

주소가 공유된다는 사실만으로 coherence, permission, ordering, failure semantics가 동일한 것은 아니다. CXL 장치의 지원 기능 및 memory mode는 host/OS/device에서 확인하고 일반 PCIe 카드에 자동 적용하지 않는다. 실제 fabric 간 latency를 generic peak 수치로 우열화하지 않는다.

## 5. AMD SEV: 기밀 컴퓨팅의 신뢰 경계

AMD 공식 개발자 자료 [4][5]는 Secure Encrypted Virtualization 계열의 VM별 memory encryption, CPU register state 보호, SNP memory integrity, Trusted I/O 확장을 설명한다. 데이터 암호화만으로 VM이 모든 위협에서 보호되는 것은 아니다. 지원 CPU, firmware, OS/hypervisor, guest policy와 attestation verifier가 함께 필요하다.

| 기술 | 제공하는 목표 | 별도로 확인할 사항 |
|---|---|---|
| SME | 시스템 memory encryption | platform 설정과 threat model |
| SEV | VM memory를 키별 격리 | guest/hypervisor 지원 |
| SEV-ES | VM exit 시 register state 보호 | guest communication protocol |
| SEV-SNP | memory integrity 및 isolation 강화 | firmware/TCB, policy, attestation |
| SEV-TIO | 지원되는 PCIe device까지 TEE 확장 | TDISP 지원, device authentication, platform 구성 |

SEV-TIO firmware interface specification의 공개 0.92(2026년 8월) 표기는 문서 개정 상태이며 모든 device/platform의 GA를 의미하지 않는다.[4] PCI-SIG TDISP는 trusted device interface security의 표준 체계 중 하나다. 실제 TEE 범위를 diagram으로 명시해야 한다.

~~~mermaid
flowchart TD
 O["Remote verifier / workload owner"] --> V["Verify signed report + nonce + policy"]
 V --> K["Trusted key release decision"]
 K --> G["Confidential VM"]
 subgraph H["Host platform"]
 G --> M["Guest-private memory"]
 G --> I["Explicit shared I/O buffer"]
 P["AMD Secure Processor / hardware trust root"] --> G
 P --> M
 I --> D["Authorized I/O interface"]
 X["Host OS/hypervisor: outside guest trust boundary"] --> I
 end
~~~

논리적 신뢰 경계이며 firmware 내부 설계도가 아니다. shared buffer 및 external I/O가 항상 private data 보호를 보장하지 않는다. Trusted I/O가 지원되는 경우에도 device와 firmware의 인증 및 policy가 추가로 필요하다.

### 5.1 Remote attestation의 안전한 검증 흐름
1. 서비스 소유자가 허용할 guest measurement, TCB, policy 및 freshness 조건을 정의한다.
2. 검증자가 신선한 challenge를 준비하고 signed attestation report를 받는다.
3. trusted endorsement certificate chain과 서명을 검증하고 report의 challenge binding, measurement, policy, TCB 상태를 대조한다.
4. 모든 gate가 만족된 경우에만 workload secret을 전달한다. 불충족이면 deny하고 이유를 기록한다.
5. 업데이트 후 새 measurement 및 TCB 정책으로 다시 평가한다.

실제 cryptographic verifier는 AMD 공식 문서와 검토된 라이브러리를 사용한다. 이 문서는 공격법, protection bypass, exploit 재현 또는 키 추출 절차를 제공하지 않는다.

### 5.2 Threat model의 한계
- memory confidentiality, integrity, availability는 서로 다르다. 호스트가 VM 실행을 중단하는 문제 등 availability는 별도 운영 정책이다.
- guest OS와 workload의 bug는 별도 patch 관리가 필요하다.
- shared I/O, logging, output channel에 private data가 노출되지 않도록 데이터 분류와 application 정책을 적용한다.
- firmware 및 hardware 지원의 신뢰 경계와 알려진 제한을 제품의 공식 security bulletin/TCB 정책으로 확인한다.
- 암호화 overhead는 memory-intensive, syscall-heavy, I/O-heavy workload에서 별도로 측정한다.

| defensive validation | gate |
|---|---|
| supported feature inventory | CPU/FW/kernel/guest/policy 조합 |
| attestation unit tests | 정상/만료/불일치 report에 대한 verifier의 deny/accept |
| secret lifecycle | 검증 전 미전달, 사용 후 폐기 정책 |
| memory pressure + recovery | guest correctness, no unintended disclosure in approved diagnostics |
| software update | new measurement/TCB baseline, rollout/rollback policy |

정상적인 자체 검증에 제한하며 실제 attestation을 본 리뷰에서 수행하지 않았다.

## 6. RAS — 오류가 없는 시스템보다 오류를 정확히 다루는 시스템

RAS = Reliability, Availability, Serviceability. 오류 발견·기록·가능한 경우 correction·격리·복구가 목적이다. AMD SMI [6], Linux AMDGPU RAS [7]은 correctable/uncorrectable error counts 및 CPER record, VRAM bad page reporting을 설명한다. MI300A 제품 페이지 [8]도 ECC, page retirement/avoidance 지원을 표기한다. 지원 IP block 및 정보의 가시성은 GPU/driver/platform에 따라 다르다.

~~~mermaid
flowchart TD
 E["Physical/transient/permanent error"] --> D["Detect: parity / ECC / protocol check"]
 D --> C{"Correctable under code?"}
 C -->|Yes| L["Correct + count + trend"]
 C -->|No| U["Report uncorrectable + isolate"]
 L --> P{"Policy / recurrence threshold"}
 P -->|Normal| M["Continue monitoring"]
 P -->|Review required| R["Drain workload / service"]
 U --> R
 R --> A["Preserve CPER + firmware + workload logs"]
 A --> F["Root cause / replace / qualified recovery"]
 F --> M
~~~

이는 일반 대응 정책이며 AMD 내부 page retirement threshold나 service procedure가 아니다.

### 6.1 Parity, ECC, SECDED
Parity는 제한된 오류 검출 방식이다. SECDED(Single Error Correction, Double Error Detection)는 전형적인 확장 Hamming code의 성질로 단일 bit error를 수정하고 이중 bit error를 검출한다. 실제 DRAM/HBM/GPU IP block이 사용하는 ECC codeword, chipkill-like capability, scrubbing/repair 지원은 제품별로 확인한다.

교육용 Hamming(7,4) + overall parity 예제는 4 data +3 check +1 overall parity bit의 8-bit codeword를 사용한다. 단일 bit 오류의 syndrome 및 parity로 correction, 이중 bit 오류를 reject한다. 3개 이상의 오류에는 일반적인 보증이 없다. 이는 AMD 제품 ECC의 reverse engineering이나 구현 복제가 아니다. companion Python은 모든 16개 data pattern에 대해 8개 단일 오류와 28개 이중 오류의 조합을 모델에서 검사한다.

### 6.2 Error taxonomy
| 오류 | 가능한 원인(가설) | 관측할 정보 |
|---|---|---|
| Correctable ECC | transient, marginal memory, recurring cell | IP block, count delta, time/location |
| Uncorrectable ECC | multi-bit/persistent error, code limit | CPER, job status, affected region |
| PCIe AER | signal/protocol/link transition | link state, error class, timestamp |
| Watchdog timeout | hang, scheduler delay, firmware issue | last progress, queue, driver log |
| Silent data corruption | 미검출 오류 또는 SW/algorithm bug | end-to-end golden result/checksum |

Correctable count가 1이라는 사실은 영구 불량도, 항상 정상도 단정하지 못한다. 누적 카운터는 reset/driver reload/wrap으로 감소할 수 있다. rate 계산의 관측 기간과 reset event를 기록한다. uncorrectable error 이후 출력이 유효하다고 가정하지 않는다. 오류가 없었던 기간과 데이터량을 함께 보존한다.

### 6.3 CPER와 telemetry
CPER(Common Platform Error Record)는 error report 형식이고 ECC는 오류 검출/수정 메커니즘이다. AMD SMI 문서는 CPER, ECC count 조회 및 RAS 정보 API를 제공한다.[6]
아래 명령은 지원 Linux host에서 read-only inventory 및 로그 확인의 예이다. 일부 환경은 권한이 필요하며 명령 실패/unsupported는 PASS가 아니다.

~~~bash
uname -a
lspci -nn
command -v amd-smi
amd-smi ras --help
# 지원되는 경우에만 아래 디렉토리의 파일 목록 조회
ls /sys/class/drm/card*/device/ras/
# 승인된 운영 계정으로 kernel log를 읽는다.
dmesg --level=err,warn
~~~

RAS record 삭제, error count 초기화, ECC 비활성화, 임의 fault injection은 수행하지 않는다. 실제 CLI 옵션은 설치된 AMD SMI version의 도움말을 확인한다. kernel log 및 CPER에는 민감한 환경 정보가 포함될 수 있으므로 공개 전 검토한다.

### 6.4 Availability 계산
가정 MTBF 1000 h, MTTR 4 h의 단순 repairable two-state model: availability = MTBF/(MTBF+MTTR)=99.6016%. 실제 cluster failure는 독립성 가정이 깨질 수 있으며 common-mode firmware, rack cooling, power/network 장애는 correlated risk를 만든다.

1000개 장치 각각의 독립 availability가 .999라면 모두 가용할 확률은 .999^1000≈36.77%. 이것은 실제 Lux/Helios의 가용률이 아니다. 모든 GPU가 동시에 필요하다는 가정이 매우 강하고, scheduler의 spare/degraded capacity와 redundancy에 따라 서비스 가용성이 달라진다. 단일 제품 신뢰성 수치를 cluster SLO로 직접 복사하지 않는다.

## 7. 전력·열·신호 무결성 — 물리적 sign-off의 구조

### 7.1 Power management
일반 CMOS dynamic power P_dyn≈αCV²f. 정규화 가정 V=1.0→0.9, f 동일, α/C 동일이면 dynamic component는 0.81배. leakage, regulator efficiency, workload·frequency 변화가 있어 wall power를 그대로 예측하지 못한다. 제품별 DVFS/boost/power policy는 vendor-supported configuration에서 확인하며 임의 voltage/frequency override를 권장하지 않는다.

### 7.2 열
간단한 steady-state model ΔT=P×Rθ. 가정 100 W와 0.3 K/W → 30 K. 실제 multi-die package에는 hot spot, thermal capacitance, interface material, cooling flow, neighboring die coupling 등이 존재한다. transient response는 time constant와 power sequence에 따라 달라진다. power limit, thermal design power, wall power, peak sensor reading은 서로 다른 값이다.

### 7.3 SerDes / SI
송신기-채널-수신기의 differential link는 손실·반사·crosstalk·jitter의 영향을 받는다. NRZ는 2개 level, PAM4는 4개 level로 심볼당 2 bits를 표현한다. 같은 baud rate에서 PAM4의 정보량이 높아질 수 있지만 eye의 voltage margin이 줄어드는 trade-off가 있다. 실제 FEC/encoding overhead, receiver/equalization, channel loss budget은 해당 link standard와 vendor 문서에 맞춘다.
Eye opening은 시간/전압 margin의 관찰이고 BER은 오류 통계이다. 오실로스코프 eye, BERT/PRBS, vendor transceiver counters는 서로 보완한다. 오류 0개 관측의 95% Poisson upper bound ≈3/N은 독립적이고 일정한 error process에 대한 근사이다. FEC 전후, lane별, 온도별, pattern별 분모가 필요하다.

~~~mermaid
flowchart LR
 T["TX"] --> C["PCB/package/channel"]
 C --> R["RX / equalization"]
 R --> F["Error detection / correction"]
 F --> M["Counter / protocol health"]
 T -.-> P["Timing/power/environment context"]
 C -.-> P
 R -.-> P
~~~

### 7.4 Shmoo, PVT와 안전한 테스트
Shmoo plot은 두 변수에 대한 PASS/FAIL 공간을 그려 동작 margin을 비교하는 방법이다. PVT(Process, Voltage, Temperature) 중 process는 sample 간 variation, voltage/temperature는 승인된 operating envelope와 계측 조건에 따라 평가한다. 좌표마다 test ID, dwell time, workload hash, condition, raw error count를 붙인다. 한 sample의 green 영역은 생산 전체를 보증하지 않는다.
가상의 3×3 normalized operating point 실험을 아래로 나타낼 수 있다. 실제 AMD rail/temperature/clock 값이 아니며 장비 설정 지시가 아니다.

| condition | low approved band | nominal band | high approved band |
|---|---|---|---|
| mode A | PASS | PASS | PASS |
| mode B | FAIL | PASS | PASS |
| mode C | FAIL | FAIL | PASS |

검증 장비의 정확도와 cable/probe loading, thermal stabilization 및 sample selection을 기록한다. 실제 power/thermal envelope를 위반하는 시험은 수행하지 않는다.

## 8. 펌웨어와 부트, 플랫폼 버전 관리

컴퓨팅 제품의 부팅은 power/reset/clock의 초기 상태, ROM 및 firmware 정책, DRAM training, device enumeration, OS driver probe, runtime readiness로 이어진다. CPU/GPU/FPGA/DPU 제품에서 stage 명칭과 책임 주체가 다르다. AGESA는 AMD x86 플랫폼의 silicon initialization 관련 firmware 기술로 알려져 있지만 OEM BIOS 내부 구현과 세대별 sequence는 공개 범위를 넘어 단정하지 않는다.

~~~mermaid
flowchart TD
 P["Power-good / reset"] --> F["Platform firmware / memory init"]
 F --> E["Device enumeration"]
 E --> K["OS + drivers"]
 K --> R["Runtime / workload"]
 R --> H["Health + telemetry"]
 H -. "controlled recovery" .-> F
~~~

| test | first artifact |
|---|---|
| cold boot | power/boot timestamp, POST/console |
| warm reboot | retained state, enumeration consistency |
| FW upgrade | signed/approved image, before/after version |
| rollback | supported path + workload baseline |
| device replacement | inventory, policy, acceptance |
| suspend/resume where supported | sequence and device health |

장비에 맞는 공식 업데이트 경로와 rollback 정책만 사용한다. 실물 firmware 수정/플래시 시험은 이 문서에서 진행하지 않았다.

## 9. Engineering leadership: release gate와 결함 분류

| severity (제안) | 예시 | 결정 |
|---|---|---|
| Critical | silent corruption, isolation failure, unsafe state | release block + containment |
| High | repeatable crash, uncorrectable error, data loss | owner와 repro, mitigation 검증 |
| Medium | 조건부 성능 저하, recoverable error | impact/coverage 확인, 일정 판단 |
| Low | telemetry 표시/문서 불일치 | 추적 및 수정 |

AMD 내부 severity 등급을 뜻하지 않는다. root cause unknown과 defect not reproduced는 다른 상태다. FAIL을 PASS로 덮지 않고 known-good baseline, first failure, minimal repro, negative evidence, next hypothesis, version/environment manifest를 보존한다.

### 최종 검증 매트릭스
| 영역 | unit | subsystem | system |
|---|---|---|---|
| DPU/NIC | packet correctness | queue/flow/offload | cluster goodput/SLO |
| RDMA | buffer ownership | completion ordering | collective/recovery |
| SEV | verifier policy | confidential VM lifecycle | protected service operation |
| RAS | model/reference | counter/record | failure isolation/replay |
| Power/Thermal | sensor calibration | load transient | sustained workload |
| SI | channel/link margin | throughput + errors | recovery + end-to-end integrity |
| Firmware | version/manifest | boot/device readiness | upgrade and rollback |

공개 자료로 실제 내부 sign-off 결과나 결함률을 추정하지 않는다. 사용자는 [공통 모델](amd_core_models.py)을 Python으로 실행하여 packet rate, BDP, ECC 모델 및 가용성 계산을 재현할 수 있다.

## 10. 참고 자료
1. [AMD Pensando DPU technology](https://www.amd.com/en/products/data-processing-units/pensando.html)
2. [AMD AI NIC technology](https://www.amd.com/en/products/network-interface-cards/pensando.html)
3. [AMD Advancing AI 2024: Salina and Pollara introduction](https://www.amd.com/en/newsroom/press-releases/2024-10-10-amd-delivers-leadership-ai-performance-with-amd-in.html)
4. [AMD SEV developer resources and revision history](https://www.amd.com/en/developer/sev.html)
5. [AMD EPYC confidential computing](https://www.amd.com/en/products/processors/server/epyc/confidential-computing.html)
6. [AMD SMI RAS documentation (development version, check installed release)](https://rocmdocs.amd.com/projects/amdsmi/en/develop/conceptual/ras.html)
7. [Linux kernel AMDGPU RAS](https://kernel.org/doc/html/latest/gpu/amdgpu/ras.html)
8. [AMD MI300A product RAS features](https://www.amd.com/en/products/accelerators/instinct/mi300/mi300a.html)
9. [AMD Instinct system acceptance guide](https://instinct.docs.amd.com/projects/system-acceptance/en/latest/)

**결론:** 제품의 정상 성능과 장애 발생 후 데이터 정확성·복구성을 함께 설계해야 한다. DPU/NIC의 데이터 이동, SEV의 trust boundary, RAS의 error evidence, power/thermal/SI의 physical margin은 독립된 요구이지만 마지막에는 하나의 시스템 acceptance 결과로 연결된다.
