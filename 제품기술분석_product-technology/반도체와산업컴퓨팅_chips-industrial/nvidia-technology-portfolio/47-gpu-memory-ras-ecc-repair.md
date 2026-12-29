# 47. NVIDIA GPU Memory RAS — ECC, Error Containment, Row Remapping, HBM/L2 Repair

기준일 2026-12-29 KST. NVIDIA GPU Memory Error Management 공식 문서 및 Xid catalog에 기반한 독립 reliability review. 실물 GPU 오류 발생, fault injection, reset, reboot, RMA 진단은 모두 NOT_RUN. 독립적인 소형 Hamming SECDED 코드의 정상/오류 cases만 CPU에서 검사했다. [목차](README.md).

## 1. RAS의 목표는 성능이 아니라 신뢰 가능한 서비스

Reliability는 정상 결과를 제공하는 성질, availability는 서비스 사용 가능성, serviceability는 장애 발견/진단/복구의 용이성을 뜻한다. GPU memory 오류에서 corrected, detected uncorrectable, contained, uncontained, repaired 등의 상태를 구별한다.

| 용어 | 의미 | 한계 |
|---|---|---|
| ECC | redundant check bits로 일부 오류 수정/검출 | 보호 범위 및 code에 의존 |
| SBE/DBE | single/double-bit error | syndrome과 physical failure cause는 다름 |
| error containment | 잘못된 데이터의 영향 범위를 제한 | 실패할 수 있음 |
| dynamic page offlining | 문제가 있는 page를 software allocation에서 제외 | hardware repair와 다름 |
| row remapping | spare DRAM row로 대체 | pending과 active 구별 |
| RAS repair | 지원 Blackwell의 spare channel/L2 slice 대체 | select product 기능 |

NVIDIA의 현재 memory management guide [1]는 Ampere 이후 memory resilience 기능을 설명한다. 모든 consumer GPU와 SKU에서 동일한 feature를 제공한다고 일반화하지 않는다.

## 2. ECC 수학: 작은 SECDED reference

SECDED는 Single Error Correction, Double Error Detection이라는 보호 목표를 가진다. 교육용 extended Hamming(8,4)은 4 data bits, 3 Hamming parity bits, 1 overall parity bit를 사용한다. Minimum Hamming distance 4로 단일 비트 수정 및 이중 비트 검출을 할 수 있다.

| parity / syndrome | 단순 8-bit 모델의 판단 |
|---|---|
| overall parity even, syndrome=0 | clean (보장 범위 내) |
| overall parity odd, syndrome≠0 | single-bit correction at syndrome position |
| overall parity odd, syndrome=0 | overall parity bit correction |
| overall parity even, syndrome≠0 | detected double-bit, no correction |

~~~mermaid
flowchart TD
    A[Small encoded word] --> B[Syndrome + overall parity]
    B --> C{Code outcome}
    C -->|Clean| D[Return data]
    C -->|Single error| E[Correct and return data]
    C -->|Detected double error| F[Report uncorrectable in toy model]
~~~

[실행 코드](numerical_reference.py)는 16개 data values에 대해 다음 cases를 전수 확인했다.

| Case | 수 | 실제 결과 |
|---|---:|---|
| no corruption | 16 | clean + exact original data |
| each one-bit corruption | 16×8=128 | corrected + exact original data |
| each two-bit corruption | 16×28=448 | detected, data not returned |

총 592 cases. 이는 순수 CPU toy code이다. NVIDIA의 실제 HBM ECC bit mapping, on-die ECC, interleaving, protection scope, ECC implementation을 모사하거나 실물 오류를 유발한 것이 아니다. 세 비트 이상 오류에서의 안전한 판단은 보장하지 않는다.

## 3. Containment와 page offlining

공식 guide [2,3]에서 supported datacenter GPUs의 contained uncorrectable error는 영향을 받는 application을 종료하고 해당 page를 이후 allocation에서 제외하는 방식으로 설명된다. Unaffected workloads를 계속 실행할 수 있는 경우가 있으나, 모든 오류를 containment할 수 있는 것은 아니다.

~~~mermaid
flowchart TD
    A[Observed memory error] --> B{Correctable or uncorrectable?}
    B -->|Correctable| C[Record and follow product health policy]
    B -->|Uncorrectable| D{Containment successful?}
    D -->|Yes| E[Retire affected workload / page under documented policy]
    D -->|No| F[Escalate incident according to vendor procedure]
    E --> G[Review pending hardware remap/repair]
    F --> G
    G --> H[Authorized maintenance and post-recovery qualification]
~~~

이 흐름은 operating procedure의 개념도이며 실제 reset/reboot를 수행하는 지침이 아니다. Vendor와 운영자의 지원되는 recovery action을 확인해야 한다.

## 4. Row remapping과 spare resources

NVIDIA는 Ampere 이후 row-remapping을 legacy page retirement의 hardware-level 개선으로 설명한다 [4]. 문제가 있는 DRAM row를 spare row로 대체하고 필요한 reset 이후 적용할 수 있다. Guide는 up to 512 remappings를 표기한다. 해당 수치는 실제 남은 spare row 수, per-bank limit, failure flag와 동일하지 않다.

| 상태 | 해석 |
|---|---|
| retired/offlined page | software-visible allocation 제외 |
| recorded remap | remap entry가 기록됨 |
| pending remap | 아직 hardware에 적용되지 않았을 수 있음 |
| active repaired row | 실제 대체 자원 사용 상태 |
| remapping failure | vendor qualification/RMA 판단 필요 |

사용자가 관찰한 InfoROM entry count를 실제 active hardware remap count로 무조건 해석하지 않는다. Pending/failed 및 resource-specific statistics를 함께 본다.

## 5. Blackwell RAS repair의 추가 범위

공식 최신 guide [5]는 일부 Blackwell 제품의 DRAM channel 또는 L2 cache slice spare replacement를 설명한다. 동일 bank에서 row remap이 반복되는 경우에 spare availability 등의 조건으로 channel repair가 시도될 수 있다. Repair 표시와 실제 활성화는 다른 단계다.

공식 memory guide는 channel repair 적용에 reboot가 필요하다고 설명한다. Xid catalog는 error/location 및 함께 발생한 event에 따라 후속 조치가 달라지는 사례를 명시한다 [6]. 단일 Xid 번호만으로 reset/reboot 또는 hardware replacement를 결정하지 않는다.

| 관측 | 가능한 의미 (정확한 version 확인 필요) |
|---|---|
| Xid 48 | uncorrectable ECC event |
| Xid 94/95 | contained/uncontained ECC event |
| Xid 63/64 | row-remapping entry 관련 event |
| Xid 160 | memory repair 대상 표시 |
| GPU recovery action | supported operational guidance |

위 표는 [7]의 documented reporting을 요약한 것이며 universal error map은 아니다. Preview operational event catalog [8]는 legacy Xid와 structured event를 함께 설명한다. Preview 기능이 deployed fleet에서 지원된다고 단정하지 않는다.

## 6. 오류 통계와 field reliability

Corrected error counter의 증가만으로 root cause를 확정할 수 없다. Device UUID, cumulative counter reset, observation duration, software version, workload, temperature, repair status 및 known-good reference를 연결한다.

가상 100 devices×24 h=2,400 device-hours. 동일 관찰 조건에서 events 6건이라면 raw event rate=0.0025 events/device-hour. Independent device failures 또는 FIT를 직접 의미하지 않는다. 동일 장치의 반복 events, censored observation 및 correlated failures를 분리한다.

## 7. Read-only evidence와 운영 제한

본인이 관리하는 GPU host에서 지원되는 telemetry를 확인하는 예:
~~~bash
nvidia-smi -L
nvidia-smi -q
journalctl -k -b --no-pager
~~~
이번 연구에서 실행하지 않았다. 실제 오류 발생 또는 device reset 등의 변경 작업은 수행하지 않는다. 운영자가 승인한 vendor support procedure 및 maintenance window를 따른다. RMA는 official field diagnostic과 해당 제품 정책에 따라 판단한다 [9].

## 8. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| RS01 | SKU/support | exact architecture and documented features |
| RS02 | error class | corrected vs uncorrectable |
| RS03 | containment | affected scope and workload evidence |
| RS04 | page offlining | driver-visible state |
| RS05 | remap | recorded/pending/active/failure |
| RS06 | repair | supported spare resource and status |
| RS07 | event correlation | time, identity, Xid/version |
| RS08 | application | independent data integrity |
| RS09 | recovery | authorized maintenance and requalification |
| RS10 | statistics | events/exposure, reset-aware counters |
| RS11 | field escalation | vendor diagnosis and policy |
| RS12 | release | no unsupported claims of repaired or safe state |

## 원문
- [1] [NVIDIA GPU Memory Error Management overview](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/overview.html)
- [2] [Dynamic page offlining](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/dynamic-page-offlining.html)
- [3] [Contained ECC error response, 620](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/620/response-to-uncorrectable-contained-ecc-errors.html)
- [4] [Row remapping](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/row-remapping.html)
- [5] [RAS repair](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/hbm-channel-repair.html)
- [6] [Analyzing Xid catalog](https://docs.nvidia.com/deploy/xid-errors/latest/analyzing-xid-catalog.html)
- [7] [User-visible statistics](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/user-visible-statistics.html)
- [8] [GPU Operational Event Catalog (Preview)](https://docs.nvidia.com/deploy/gpu-operational-events/620/event-catalog.html)
- [9] [RMA policy](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/latest/rma-policy-thresholds-for-row-remapping.html)
- [10] [nvidia-smi documentation](https://docs.nvidia.com/deploy/nvidia-smi/)
