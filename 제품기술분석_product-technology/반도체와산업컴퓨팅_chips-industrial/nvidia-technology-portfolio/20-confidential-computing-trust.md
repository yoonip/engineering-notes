# 20. NVIDIA Confidential Computing: 신뢰 경계, Attestation, 모델 보호

확인일 2026-12-28. NVIDIA 공개 deployment/reference 문서 기반 방어적 architecture review. 실제 attestation service, GPU confidential mode, key-release infrastructure의 설치/검증은 하지 않았다. [목차](README.md).

## 1. 데이터 보호의 세 범위

| 범위 | 일반적 목적 | 예시 |
|---|---|---|
| at rest | 저장 데이터 보호 | encrypted disks/model artifacts |
| in transit | 전송 보호 | TLS/approved protected interconnect |
| in use | 실행 중 데이터 보호 | hardware-supported trusted execution environment |

Confidential Computing(CC)은 지원 platform에서 실행 중인 workload와 data/model을 보호하기 위한 hardware/software 기능이다 [C1]. 암호화된 저장소나 network encryption만으로 같은 보호가 자동 제공되지 않으며 CC가 application의 모든 보안 문제를 해결하는 것도 아니다.

## 2. Deployment boundary

NVIDIA의 overview는 confidential bare metal(CBM), confidential VM(CVM), confidential container(CoCo)를 구분한다. 실제 support는 CPU/GPU/OS, firmware, driver 및 product release에 따라 달라진다.

~~~mermaid
flowchart TB
    A[Model or data owner] --> B[Approved encrypted artifacts]
    V[Independent verifier] --> K[Policy-controlled key service]
    B --> T[Trusted workload boundary]
    T --> V
    K --> T
    T --> G[Supported protected GPU execution]
    H[Host infrastructure outside selected trust boundary] -.-> T
~~~

개념적인 trust diagram이며 실제 product-specific protocol 또는 인증서 형식을 구현한 것이 아니다.

CVM guide [C2]는 AMD SEV-SNP 또는 Intel TDX를 이용한 host TEE와 지원 Hopper/Blackwell GPU를 결합하는 구성을 설명한다. GPU mode의 single/multi-GPU 가능 범위를 versioned supported platform matrix에서 확인한다. MIG/vGPU와 confidential computing의 결합을 일반적으로 보장하지 않는다.

## 3. Attestation과 authorization

Attestation은 platform의 measurement/evidence를 verifier가 known-good reference와 policy에 따라 검토하는 절차다. Attestation 결과와 사용자 인증, application authorization, business permissions는 서로 다르다.

~~~mermaid
sequenceDiagram
    participant W as Workload owner
    participant T as Trusted workload
    participant V as Verifier
    participant K as Key service
    W->>K: Define approved policy
    T->>V: Platform evidence
    V->>V: Authenticity, freshness, policy evaluation
    V-->>K: Trusted verification result
    K-->>T: Release only if authorized and verified
~~~

공식 key-release flow [C3]는 CPU/GPU evidence, guest measurements 및 verifier freshness를 정책에 연결하는 구성을 설명한다. 안전한 운영에서는 validation 실패나 evidence 불충분 시 보호된 자원을 제공하지 않는 fail-closed 정책이 필요하다. 구체적인 key-material 처리, credentials, service endpoints 또는 실환경 공격 재현 방법은 이 문서에 포함하지 않는다.

| 확인 대상 | 질문 |
|---|---|
| authenticity | evidence origin이 신뢰할 수 있는가 |
| freshness | 이번 요청에 대응하는 유효한 evidence인가 |
| measurements | approved image/firmware/config에 해당하는가 |
| policy | 해당 workload와 자원에 허가되었는가 |
| lifecycle | update/revocation/expiration 관리가 되는가 |
| audit | sensitive data 없이 판단 기록을 남길 수 있는가 |

## 4. 제품화 상태와 버전

NVIDIA Confidential Containers reference architecture release notes [C4]는 2026-04-29 v1.0.0 GA를 보고한다. 초기 지원 목록에는 H100/H200, B200, RTX PRO 6000 Blackwell Server Edition의 특정 구성이 포함된다. 모든 SKU, MIG profile, Kubernetes 배포 환경을 지원한다고 해석하지 않는다. 최신 문서의 Dev branch와 stable release를 구별해야 한다.

CoCo의 attestation guide [C5]는 TEE와 application/agent policy의 구분을 설명한다. Guest protection과 host에서 요청하는 작업에 대한 정책을 별도 검토한다. 실제 certificate 및 deployment validation은 확보하지 못했다.

## 5. Threat model 및 잔여 위험

| 보호 목표 | 필요한 evidence | 잔여 고려 사항 |
|---|---|---|
| model IP | approved artifact and trust boundary | application output disclosures |
| data in use | documented protected platform configuration | application-level data handling |
| access | identity and authorization | misconfiguration and operator policies |
| integrity | verified versions and measurements | legitimate software bugs |
| availability | monitoring and recovery | CC가 DoS를 제거하지 않음 |
| compliance | documented policy and independent review | legal/organizational requirements |

Attestation 성공은 workload correctness, side-channel absence, availability 및 모든 compliance 요구를 자동 증명하지 않는다. 공급업체의 threat model 범위와 exclusions를 확인하고 필요한 independent security review를 요청한다.

## 6. 검증 매트릭스 — 방어적 acceptance

| ID | 검증 | evidence |
|---|---|---|
| CC01 | supported platform | SKU, release and support matrix |
| CC02 | measured artifact | approved image and firmware identity |
| CC03 | verifier | documented verification and policy |
| CC04 | denied release | no access when verification is incomplete |
| CC05 | authorized release | legitimate approved workload |
| CC06 | lifecycle | supported update and review process |
| CC07 | secrets handling | approved key management policy |
| CC08 | audit | no secret-bearing logs |
| CC09 | application | numerical correctness and data governance |
| CC10 | performance | protected vs baseline matched workload |
| CC11 | recovery | documented restart/availability behavior |
| CC12 | residual risk | reviewed threat model and limitations |

위 항목은 controlled validation requirements이며 제3자 infrastructure나 실제 비공개 시스템의 침투, 우회, 취약점 재현 방법이 아니다. 제품 및 보안 담당자의 승인된 절차와 공식 가이드가 필요하다.

## 7. 리더 판단

Confidential AI의 제품 가치에는 GPU 성능만 아니라 신뢰 가능한 execution boundary, reproducible attestation evidence, key-management lifecycle, 지원 가능한 운영 및 애플리케이션의 정확성이 포함된다. 공개 제품 문서에 명시된 보호 범위와 독립적 검증을 구별해야 한다.

## 원문
- [C1] [NVIDIA Confidential Computing overview](https://docs.nvidia.com/confidential-computing/overview)
- [C2] [Confidential virtual machines — development documentation](https://docs.nvidia.com/confidential-computing/virtual-machines/dev)
- [C3] [Reference architecture: attestation and key release](https://docs.nvidia.com/reference-architectures/deploying-proprietary-models-confidential-compute-self-hosted-vms/attestation-and-key-release-flow)
- [C4] [Confidential Containers release notes](https://docs.nvidia.com/confidential-computing/containers/dev/release-notes)
- [C5] [Confidential Containers attestation](https://docs.nvidia.com/confidential-computing/containers/attestation)
- [C6] [Enterprise AI Factory security and governance](https://docs.nvidia.com/ai-enterprise/ai-factory/core-reference-design/security-and-governance)
