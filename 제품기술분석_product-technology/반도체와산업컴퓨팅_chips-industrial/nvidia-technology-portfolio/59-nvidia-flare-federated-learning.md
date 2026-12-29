# 59. NVIDIA FLARE — 연합학습, FedAvg, 독립 데이터 환경과 검증

기준일 2026-12-29. [목차](README.md). 공개 NVIDIA FLARE SDK 및 source repository를 바탕으로 한 독립 distributed ML review. 실제 사이트/네트워크/FLARE SDK, 모델 학습 및 개인정보는 NOT_RUN. 합성 weighted aggregation을 CPU reference로만 검증했다.

## 1. Centralized training, distributed training, federated learning

| 형태 | 데이터 및 execution | 중요한 경계 |
|---|---|---|
| centralized | 한 환경에서 data/model 학습 | data collection and governance |
| distributed data parallel | 여러 worker, 공동 training system | gradient sync, homogeneous assumptions |
| federated | independently controlled sites | local policy, coordination, aggregation |

NVIDIA FLARE(Federated Learning Application Runtime Environment)는 여러 사이트에서 local computation을 수행하고 application-defined 결과를 교환하는 공개 Python SDK이다 [1,2]. Source dataset을 각 site에 남기는 것과 privacy가 완벽히 보장되는 것은 다르다. 공유 model update 역시 민감한 정보를 포함할 수 있으므로 security/privacy review가 필요하다.

~~~mermaid
flowchart TD
    S[Coordinator / versioned model] --> A[Site A local execution]
    S --> B[Site B local execution]
    S --> C[Site C local execution]
    DA[Site A approved local dataset] --> A
    DB[Site B approved local dataset] --> B
    DC[Site C approved local dataset] --> C
    A --> R[Validated model updates]
    B --> R
    C --> R
    R --> G[Aggregation and independent evaluation]
    G --> S
~~~

개념도이며 actual deployment topology나 보안 설정 지침이 아니다.

## 2. FedAvg의 수학

Global parameter θ. Site i가 local training으로 θ_i를 얻고 local sample count n_i에 비례하여 평균하면:
θ_new = sum_i(n_i θ_i)/sum_i(n_i).

실제 합성 example:
| site | samples | local model vector |
|---|---:|---|
| A | 100 | [2,4] |
| B | 300 | [6,8] |

Weighted average=[(100×2+300×6)/400,(100×4+300×8)/400]=[5,7].
Unweighted average=[4,6].
[실행 코드](numerics_reference_lab.mjs)는 weighted result 및 mismatched shape rejection을 확인했다. 실제 FLARE workflow나 학습 결과가 아니다.

Site sample count를 신뢰 가능한 policy로 검토해야 한다. 단순 데이터 수 기반 averaging이 항상 공평하거나 최적의 성능을 만드는 것은 아니다. Non-IID data, class imbalance, local epochs 및 missing clients에 따라 convergence와 subgroup quality가 달라질 수 있다.

## 3. Protocol and model lifecycle

~~~mermaid
stateDiagram-v2
    [*] --> Configured
    Configured --> RoundStarted
    RoundStarted --> LocalComputing
    LocalComputing --> UpdateReceived
    UpdateReceived --> Validated
    Validated --> Aggregated
    Aggregated --> Evaluated
    Evaluated --> RoundStarted: Next approved round
    Evaluated --> Completed: Stop criteria
    Completed --> [*]
~~~

제안 state abstraction이다. FLARE 자체 구현의 정확한 state machine이라고 주장하지 않는다.

각 update에 필요한 metadata:
- run ID 및 round ID.
- expected model schema/version.
- tensor names, shapes, dtype.
- local training configuration과 authorized contribution.
- completion status.
- aggregate artifact hash.
- independent evaluation 및 policy decision.

Late, missing, duplicate 또는 incompatible updates는 application-defined policy에 맞춰 처리해야 한다. 실제 external system에는 연결하지 않았다.

## 4. Communication cost model

100 million parameters, FP32 가정:
- model payload=400 MB.
- 5 sites 모두 full model download+upload를 한 번씩 하면 round aggregate traffic=5×2×400 MB=4 GB.
- 20 rounds라면 가정한 payload 80 GB.

Metadata, compression, transport overhead, retries, secure protocols 및 evaluation traffic 제외. Network bottleneck은 site별 bandwidth/latency와 concurrent transfers에 의존한다. Payload가 400 MB라는 사실은 실제 FLARE network traffic measurement가 아니다.

## 5. Non-IID validation

| 조건 | 확인 |
|---|---|
| IID baseline | synthetic known distribution |
| label imbalance | site and global quality |
| feature distribution shift | held-out domains |
| small site | contribution and representation |
| partial participation | documented convergence policy |
| different local epochs | stability and model drift |

Global metric 하나만으로 판단하지 않고 각 site의 approved evaluation, data splits, model version 및 uncertainty를 기록한다. Patient/employee/customer 등 실제 개인 데이터는 이번 작업에 사용하지 않는다.

## 6. Governance와 security acceptance

| 항목 | 방어적 검토 |
|---|---|
| participant identity | approved sites and access |
| local data policy | data ownership and permitted purpose |
| model update | validated schema and authorized scope |
| data minimization | approved outgoing artifacts |
| privacy review | leakage risk and mitigation assessment |
| integrity | versioned artifacts and audit |
| incident/recovery | documented procedures |

Source data가 site 안에 남는다고 model update에 의한 privacy risk가 사라지는 것은 아니다. Encryption, access controls, privacy-preserving methods 등의 요구사항은 독립된 threat model과 qualified review를 통해 승인한다. 이 글은 다른 사이트에 접근하거나 검증을 우회하는 절차를 제공하지 않는다.

## 7. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| FL01 | schema | expected model structure |
| FL02 | local synthetic dataset | known policy and split |
| FL03 | FedAvg | independent weighted reference |
| FL04 | malformed/mismatched schema | local validation failure |
| FL05 | round accounting | version and update identity |
| FL06 | non-IID | stratified quality |
| FL07 | participation | documented missing-site policy |
| FL08 | aggregation | precision and denominator |
| FL09 | communication | actual bytes/time in lab |
| FL10 | governance | permitted artifact exchange |
| FL11 | repeatability | configuration and checkpoints |
| FL12 | acceptance | independent security/quality review |

## 결론

Federated learning의 실제 engineering challenge는 aggregation formula만이 아니라 data governance, versioning, heterogeneous local computation, convergence, privacy 및 operational acceptance다. 이번 2개 assertion은 단순 수치 reference 검증에만 해당한다.

## 출처
- [1] [NVIDIA FLARE federated learning SDK](https://nvidia.github.io/NVFlare/)
- [2] [NVIDIA FLARE public source](https://github.com/nvidia/NVFlare)
