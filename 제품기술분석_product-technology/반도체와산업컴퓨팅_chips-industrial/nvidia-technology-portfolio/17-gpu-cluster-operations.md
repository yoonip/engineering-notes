# 17. DCGM·Prometheus·Slurm·Base Command Manager: GPU 데이터센터 운영 엔지니어링

확인일 2026-12-28. 공개 cluster tools 기반 독립 operations design review. 실제 cluster access 및 load test는 NOT_RUN. [목차](README.md).

## 1. 데이터센터의 세 가지 plane

~~~mermaid
flowchart TD
    U[User job / service] --> S[Scheduler]
    S --> N[Compute node allocation]
    N --> G[GPU workload]
    N --> D[DCGM / node telemetry]
    D --> E[Exporter and metrics pipeline]
    E --> P[Prometheus / dashboard]
    P --> A[Alert / operator review]
    A --> R[Authorized maintenance or workload recovery]
    R --> S
~~~

Control plane은 job admission과 allocation, data plane은 실제 GPU/CPU/network/storage workload, management/observability plane은 장치·로그·상태 수집과 운영을 담당한다. Telemetry 서비스가 살아 있다고 GPU job의 데이터 무결성이 입증되는 것은 아니다.

| 도구 | 역할 | 한계 |
|---|---|---|
| Slurm | job scheduling and resource allocation | hardware correctness를 직접 검증하지 않음 |
| Base Command Manager | cluster provisioning/management | product version과 support 확인 |
| DCGM | GPU health/telemetry/diagnostics | supported fields and GPU architecture |
| DCGM Exporter | metrics endpoint | identity labels and sampling |
| Prometheus | time-series scraping/query | missing sample과 zero 구별 |
| Grafana 등 | dashboard | raw evidence의 대체 아님 |

DCGM Exporter는 Go 기반이며 HTTP metrics endpoint를 제공한다 [O1]. 기존 hostengine과 exporter의 구성 관계를 공식 문서로 확인한다. Slurm job 제출 및 상태 관리는 Base Command Manager의 version 11 문서 [O2]에서 설명한다.

## 2. GPU utilization과 실제 유효 성능

GPU utilization counter는 field definition에 따라 특정 기간의 activity를 나타낼 수 있다. 100% activity가 theoretical Tensor Core FLOPS 100%를 의미하지 않는다.

| metric | 확인할 것 |
|---|---|
| GPU activity | sampling window and counter definition |
| memory usage | allocation vs live working set |
| temperature | sensor location and unit |
| clocks | requested vs observed frequencies |
| power | instantaneous/average, board vs facility |
| ECC/Xid | events, device IDs, cumulative counters |
| link | throughput, error/retry definition |
| application | tokens/s, step time, correctness, p99 |

가상 8 GPU job을 2시간 할당하면 16 GPU-hours. 실제 계산 코드 [platform_models.py](platform_models.py)에 포함. GPU-hours 중 productive computation의 비율을 계산하려면 GPU-idle periods, job initialization, I/O wait 및 communication을 구분해야 한다.

## 3. Metrics identity와 시간

동일 GPU의 UUID, PCI BDF, node name, MIG instance identity 및 scheduler job ID는 목적이 다르다. Node name이 재사용되거나 GPU가 교체될 수 있으므로 시간·configuration과 함께 기록한다.

~~~mermaid
flowchart LR
    A[GPU UUID / hardware identity] --> C[Time-aligned evidence]
    B[Node / job / software version] --> C
    D[Metrics / events] --> C
    C --> E[Application result and RCA]
~~~

| 데이터 품질 문제 | 잘못된 결론 | 대응 |
|---|---|---|
| scrape missing | 0 utilization으로 해석 | unavailable state |
| counter reset | negative error rate | reset-aware accounting |
| high-cardinality labels | telemetry overload | bounded label design |
| clock mismatch | 사건 순서 오판 | time sync and uncertainty |
| stale inventory | 다른 GPU에 장애 귀속 | versioned identity map |
| coarse sampling | transient missed | event logs / scoped profiling |

Gauge는 현재 값, counter는 cumulative event count와 관련된다. 실제 field type을 exporter documentation에서 확인한다. counter 증가량을 계산할 때 재시작·wrap semantics를 검토한다. 단순 moving average만 보면 짧은 power/thermal event를 놓칠 수 있다.

## 4. Job lifecycle와 failure domain

~~~mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Allocated
    Allocated --> Running
    Running --> Completed
    Running --> Failed
    Running --> Cancelled
    Failed --> Reviewed
    Reviewed --> Pending: authorized retry with new run ID
    Completed --> Archived
    Cancelled --> Archived
~~~

재시도는 최초 실패를 지우지 않아야 한다. Job scheduler state, GPU driver events 및 application-level exit status를 모두 기록한다. scheduler Completed라도 application reference mismatch가 있으면 validation PASS가 아니다.

| failure domain | 가능한 영향 |
|---|---|
| GPU/device | one task or rank |
| node | multiple ranks, CPU/network |
| rack | shared fabric, power/cooling |
| storage | checkpoint/data loading |
| scheduler | admission/placement |
| telemetry | visibility and diagnosis |

Common-cause failure와 independent device failure를 구별한다. node를 격리하거나 서비스 작업을 재배치하는 조치는 승인된 운영 정책에 따라 담당자가 수행해야 한다.

## 5. 예시 evidence manifest

~~~json
{
  "run_id": "EXAMPLE-NOT-RUN",
  "job_id": null,
  "node": null,
  "gpu_identity": null,
  "driver_version": null,
  "status": "NOT_RUN",
  "application_result": null,
  "raw_log_digest": null,
  "counter_reset_observed": null,
  "missing_sample_count": null
}
~~~

실제 기록이 없으므로 null을 사용한다. 공개 저장소에는 실제 system secrets, internal addresses 및 불필요한 identifiers를 남기지 않는다.

## 6. 관리자가 승인한 cluster에서의 상태 조회 예시

~~~bash
sinfo
squeue
sacct --help
nvidia-smi -L
nvidia-smi -q
dcgmi --help
~~~

관리자 권한을 요구하는 조작, reset, diagnostics 실행, scheduler job 삭제/중단 및 다른 사용자 workload에 대한 접근은 포함하지 않는다. 위 명령은 이번 작업에서 실행하지 않았다.

## 7. 운영 readiness 검증

| ID | 항목 | evidence |
|---|---|---|
| OP01 | provisioning | exact inventory/driver image |
| OP02 | scheduler allocation | expected resource count |
| OP03 | telemetry | expected fields and labels |
| OP04 | clock | synchronized timestamps |
| OP05 | missing metrics | absence distinct from zero |
| OP06 | job completion | application correctness |
| OP07 | performance | step latency and useful throughput |
| OP08 | event accounting | reset-aware counters |
| OP09 | failure review | incident evidence + root cause status |
| OP10 | maintenance | authorized lifecycle records |
| OP11 | capacity | allocated vs productive resources |
| OP12 | release | regression, rollout and rollback |

## 8. 판단

큰 AI cluster의 reliability는 GPU hardware뿐 아니라 scheduler, observability, version management, recovery 및 evidence quality에 의해 결정된다. 운영 dashboard는 원인을 확정하는 도구가 아니라 가설을 만들고 확인할 evidence의 출발점이다.

## 원문
- [O1] [NVIDIA DCGM Exporter](https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/dcgm-exporter.html)
- [O2] [Base Command Manager 11 / Slurm](https://docs.nvidia.com/base-command-manager/product-manuals/user/slurm)
- [O3] [GPU Operator with MIG](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-mig.html)
