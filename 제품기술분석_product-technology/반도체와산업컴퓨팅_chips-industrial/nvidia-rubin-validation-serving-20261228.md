# NVIDIA Rubin/Vera 심층 설계 리뷰 III — Serving, SLT, RAS, 경쟁 플랫폼

기준일 2026-12-28. 공개 문서와 자체 계산에 근거한 독립 제안서. 실물 Rubin, MI450X, Ironwood는 시험하지 않았으며 NVIDIA 내부 승인 정책이 아니다. [시리즈 I](nvidia-rubin-silicon-microarchitecture-20261228.md) · [시리즈 II](nvidia-rubin-rack-fabric-power-20261228.md) · [기존 리뷰](엔비디아GTC2026과베라루빈_엔지니어링리뷰_nvidia-gtc-dec2026.md).

## 1. Workload design: token 하나가 아니라 요청과 업무의 완료

Agent는 반복 inference, 검색, tool 실행, 평가, 정책 검사 등의 DAG를 실행한다. 모델과 시스템의 경계가 달라지면 GPU performance uplift가 end-to-end task speedup으로 전달되지 않을 수 있다.

~~~mermaid
flowchart TD
    A[Request] --> B[Queue and admission]
    B --> C[Prefill]
    C --> D[KV state]
    D --> E[Decode]
    E --> F{More tool calls?}
    F -->|Yes| G[Tool / retrieval / policy]
    G --> C
    F -->|No| H[Answer / completion]
~~~

| metric | 정의 |
|---|---|
| TTFT | request start에서 첫 output token까지 |
| ITL | 연속 output token의 도착 간격 |
| TPOT | 일반적으로 첫 토큰 이후 생성 시간 / 이후 token 수; 구현 정의 확인 |
| E2E latency | 요청 시작부터 완료까지 |
| Throughput | total output tokens/time |
| Goodput | 지정한 SLA·품질·완료 조건을 만족한 output 또는 tasks/time |
| Error rate | 실패 요청 / 전체 요청; timeout/cancellation 처리 정의 |
| Joules/success | energy / successful tasks |
| Cost/success | total attributable cost / successful tasks |

TTFT는 input 길이, queue, prefill에 민감하다. ITL은 decode 및 queue 경쟁에 민감하다. mean이나 peak TPS만으로 P99를 추정할 수 없다.

### 요청 대기열 모델: 단위 테스트 포함

단일 FIFO server, service=10 ms, 100개 deterministic request를 Python으로 실행했다.
| arrival interval | offered load | p50 | p99 |
|---:|---:|---:|---:|
| 12 ms | 83.3 req/s | 10 ms | 10 ms |
| 10 ms | 100 req/s | 10 ms | 10 ms |
| 8 ms | 125 req/s | 108 ms | 206 ms |

~~~mermaid
xychart-beta
    title "Synthetic FIFO overload"
    x-axis ["83.3","100","125"]
    y-axis "Latency ms" 0 --> 210
    bar [10,10,206]
    line [10,10,108]
~~~

100 req/s인 서버에 125 req/s의 요청이 들어오면 이 유한한 예제에서 backlog가 매 요청 2 ms씩 증가한다. 실제 continuous batching, multi-GPU, variable service time, stochastic arrivals, network delay를 제외한다. 모델의 역할은 왜 offered load, achieved throughput, queue latency를 같이 기록해야 하는지 이해하는 것이다.

## 2. Dynamo와 KV state: prefill/decode 분리의 조건

Dynamo 문서 [V1]는 prefill와 decode의 worker pool을 별도로 운영하는 구성을 설명한다. 긴 prompt와 많은 output token의 요구 resource가 다를 수 있으나 KV state movement가 추가된다.

| 작업 | 주된 병목 후보 | 검증 방법 |
|---|---|---|
| prompt ingestion | CPU tokenize, data retrieval | CPU timeline, input length |
| prefill | GEMM/attention, context | latency vs input length |
| KV transfer | NIC/NVLink, allocation | bytes, p99, state version |
| decode | HBM, active KV, batch | output length, ITL, BW |
| tool call | CPU/network service | p99, retries, successful tasks |
| response | queue, serialization | E2E latency, failures |

prefill–decode 분리에서 queue 비용을 포함한 break-even을 비교한다. KV cache 재사용과 offload hit ratio, transfer bytes, state allocation, context eviction, cancellation을 workload별로 집계한다. NIXL 같은 데이터 이동 라이브러리는 지원되는 transport와 runtime에 따라 동작이 달라지므로 정확한 버전을 pin 한다.

### 실험 설계 매트릭스 (제안)

| factor | levels example |
|---|---|
| input length | 128 / 2k / 32k tokens |
| output length | 64 / 256 / 1k |
| concurrency | 1 / 8 / 32 / service limit |
| architecture | aggregated / disaggregated |
| cache | cold / warm, hit distribution |
| model | same checkpoint & tokenizer |
| workload | single prompt / agent loop |
| measurement | warm-up / steady / burst |
| correctness | reference output constraints / task success |

대형 factor full factorial은 비용이 크다. 1) reference baseline; 2) 한 변수씩 sweep; 3) 상호작용 의심 쌍; 4) production-like sampled workload; 5) regression subset 순으로 설계한다. 모든 조합을 실제 수행했다는 뜻이 아니다.

## 3. NVIDIA / AMD / Google 기술 비교

공식 개별 제품 사양을 비교한다. 특히 AMD MI450X는 2026-11-12 launch를 명시하며, Helios는 MI450X 또는 MI455X 구성을 제공하는 공식 제품 설명이다 [V5,V6]. TPU7x(Ironwood) 문서 [V7]의 용량은 GiB, NVIDIA/AMD의 표기는 GB여서 단위를 혼동하지 않는다.

| 항목 | Rubin GPU | MI450X GPU | TPU7x chip |
|---|---:|---:|---:|
| Memory | 288 GB HBM4 | 288 GB HBM4 | 192 GiB HBM |
| Peak HBM BW | 19.2 TB/s (product) | 23.3 TB/s | 7.38 TB/s |
| BF16 peak | 4 PFLOPS dense | 5 PFLOPS matrix | 2.307 PFLOPS peak |
| FP4 vendor metric | 50 PFLOPS NVFP4 sparse inference | 40.3 PFLOPS OCP MXFP4 | 비교 수치 미확보 |
| Scale-up | NVLink 6 | UALink / Helios | ICI |
| Software stack | CUDA, NCCL | ROCm, RCCL | JAX/PyTorch, libtpu/XLA |
| 주요 비교 경계 | GPU endpoint | GPU endpoint | TPU chip |

FP4 수치는 encoding, sparsity, compute accounting 조건이 다르므로 순위를 매기지 않는다. BF16도 지원 kernel, operation count, accumulation 및 matrix shapes에 따라 실제 성능이 다르다. TPU7x의 192 GiB는 약 206.16 GB; runtime/RAS 예약분은 사용 가능 용량에서 차감된다.

| Rack product | GPU count | HBM capacity | scale-up advertised aggregate |
|---|---:|---:|---:|
| Vera Rubin NVL72 | 72 | 20.7 TB | 216 TB/s |
| AMD Helios MI450X configuration | 72 | 72×288 GB = 20.736 TB | Helios up to 260 TB/s |
| AMD Helios alternative configurations | 72 | up to 31 TB platform | up to 260 TB/s |

Helios 최대 용량 31 TB를 MI450X 288 GB GPU 72개의 구성과 섞지 않는다. UALink over Ethernet과 NVLink의 공개 aggregate 수치를 동일 트래픽의 payload bandwidth로 바꾸지 않는다.

### Software portability 실무 질문

- 커널이 vendor-specific low precision 또는 collective extensions에 종속되는가?
- 같은 model weights와 tokenizer, quality reference를 여러 플랫폼에 적용할 수 있는가?
- operator fallback으로 CPU 실행 또는 다른 precision이 선택되는가?
- 컴파일 시간, kernel cache, runtime, debug 기능과 library coverage가 운영 비용에 어떤 영향을 주는가?
- device memory 부족 시 KV policy와 model placement가 달라지는가?
- 제공되는 클라우드와 할당량, 공급 및 지원 계약이 실제 목표 workload와 맞는가?

평가 결론은 실제 workload에서 동일 SLA/quality의 성공 작업당 비용을 구한 뒤 내려야 한다. 제품 발표 사양만으로 절대적인 winner를 선언하지 않는다.

## 4. SLT와 RAS: 관측 가능한 오류와 실제 root cause

DCGM Diagnostics 최신 공개 가이드 [V2,V3]는 passive monitoring과 active diagnostics의 차이를 설명한다. 전자는 정상 운용 중 telemetry, 후자는 특정 workload로 기능/데이터 경로를 검증한다. active diag는 GPU/CPU/전원/냉각 자원을 사용하고 서비스와 충돌할 수 있으므로 idle 및 관리자 승인된 환경에서만 실행한다.

| evidence | 뜻 | 한계 |
|---|---|---|
| ECC corrected | 보호 범위 내 오류 수정 이벤트 | SDC 전체를 검출하지 않음 |
| ECC uncorrectable | 수정 불가 메모리 오류 | root cause 확정 아님 |
| Xid | driver가 관측한 GPU error | 단일 코드만으로 defect 확정 불가 |
| row remap/page retirement | memory health / management signal | 장치 및 버전별 해석 필요 |
| GPU reset count | 복구 또는 운영 이벤트 | 원인·영향 추적 필요 |
| NCCL timeout | collective 완료 실패 | GPU/software/fabric 여러 가설 |
| Reference mismatch | 계산/전송 결과의 차이 | 입력 및 oracle 자체 오류도 검토 |
| Thermal throttling | 온도/전력 등 제한 상태 | 품질, 발생 조건 확인 |

### FMEA (예시)

| ID | 현상 | 후보 원인 | 분리 시험 | 책임 경계 |
|---|---|---|---|---|
| F01 | boot 실패 | image, FW, power | known-good configuration comparison | platform |
| F02 | device 누락 | PCIe topology, driver | inventory and boot trace | board/system |
| F03 | 메모리 불일치 | memory, mapping, SW | independent reference | memory/driver |
| F04 | FP4 오차 증가 | scale, overflow, layer mix | controlled dtype reference | numerical |
| F05 | warm-only timeout | state, thermal, queue | cold/warm comparison | system |
| F06 | peer throughput 저하 | locality, link, routing | supported topology and baseline | fabric |
| F07 | collective hang | rank, kernel, network | smaller groups, trace | distributed |
| F08 | p99 악화 | queue, tool call, CPU | per-stage timestamps | serving |
| F09 | power throttling | profile, thermal, workload | time-aligned telemetry | PI/thermal |
| F10 | field regression | version change | canary and regression comparison | release |
| F11 | rare SDC | data path, synchronization, compute | isolated authorized lab oracle | validation |
| F12 | fleet degradation | correlated lot/site/SW | stratified trend analysis | operations |

P0 기준 예: 설명되지 않는 SDC, 제품 안전 관련 이상, 데이터 무결성 손실. 제품팀의 공식 severity 및 escalation contract가 필요하다. 위 표는 공개 정보 기반 설계 제안이며 실제 NVIDIA 결함을 보고하는 자료가 아니다.

## 5. 실물 validation에 필요한 evidence

읽기 전용 상태 확인의 예:

~~~bash
date -u
uname -a
lscpu
numactl -H
getconf PAGE_SIZE
nvidia-smi -L
nvidia-smi topo -m
nvidia-smi -q
rdma link
ibdev2netdev
dcgmi diag --help
~~~

실제 시스템에 설치되어 있지 않은 명령은 unavailable로 기록한다. 개인정보나 시스템 식별자를 공개 저장소에 그대로 공개하지 않는다. DCGM suite는 공식 문서와 관리자 승인에 따라 별도 run으로 진행하며 이 문서에서는 실행하지 않았다.

공식 tuning measurement guide [V4]와 맞춘 evidence schema:
~~~json
{
  "run_id": "EXAMPLE-NOT-RUN",
  "test_id": "GPU-COMM-001",
  "status": "NOT_RUN",
  "timestamp_utc": null,
  "platform_sku": null,
  "driver_cuda_fw": null,
  "device_and_numa_binding": null,
  "input_seed": null,
  "workload_version": null,
  "expected": "approved numerical and latency criteria",
  "observed": null,
  "counter_delta": null,
  "temperature_power": null,
  "raw_log_sha256": null,
  "reason": "No authorized target GPU allocated"
}
~~~

필수 evidence가 없으면 PASS가 아니다. FAIL과 BLOCKED와 NOT_RUN을 구별한다. 자동 재시도는 최초 실패를 지우지 않도록 하며, retry의 원인/조건/결과를 별도 run으로 남긴다.

## 6. 제조시험의 통계적 의미

독립적인 Bernoulli 시행 n번에서 failure 0건이라면 95% 단측 exact upper bound p = 1−0.05^(1/n).

| zero-failure trials | 95% upper bound |
|---:|---:|
| 3,000 | 0.00099808 (약 0.0998%) |
| 1,000,000 | 0.0000029957 (약 3 ppm) |

Python 코드에서 직접 계산했다. 매 시행이 서로 독립이고 같은 failure probability라는 가정이다. 같은 장치에서 동일한 workload를 반복하면 lot variation, common-cause defects, 시간 상관을 놓칠 수 있다. 시간당 고장률, BER, device-level failure probability는 분모가 다르며 상호 변환하려면 별도 모델이 필요하다.

### Fleet reliability example

가상 10,000 GPU, 독립 failure probability 0.001 per interval이면 기대 failure count 10, 하나 이상 failure probability = 1−0.999^10000 ≈ 99.9955%. 개별 장치가 높게 신뢰할 수 있어도 큰 fleet에서 장애 대비가 필요하다는 설명이며 NVIDIA의 actual field rate가 아니다.

설계 리더는 process lot, board revision, site, temperature band, firmware version, workload class를 stratify한 표본과 error exposure를 요구한다. fleet telemetry 변화는 correlation을 제시할 뿐 causal defect 판정에는 controlled reproducer와 FA evidence가 필요하다.

## 7. Validation release readiness checklist

| Gate | 요구 결과 | release 판단 |
|---|---|---|
| R0 | exact SKU, source revision, configuration | mismatch unresolved → HOLD |
| R1 | cold/warm boot inventory | expected devices and firmware |
| R2 | memory, compute known-answer | approved correctness criteria |
| R3 | peer and host data movement | integrity and counter baseline |
| R4 | PVT and power/thermal profile | OEM-approved margins |
| R5 | distributed workload | correct and stable collectives |
| R6 | serving workload | quality/SLA goodput |
| R7 | recovery and operability | approved recovery scenarios |
| R8 | sample coverage and field readiness | remaining risk owners |

실제 sign-off authority 및 qualification thresholds는 확보하지 못했다. test matrix는 제안일 뿐이다.

## 8. 실행 결과 및 코드 무결성

[nvidia_system_models.py](nvidia_system_models.py) 실행:
~~~bash
python3 nvidia_system_models.py
~~~

표준 라이브러리만 사용했다. 로컬 Python 환경에서 8개 unittest가 모두 통과했다. GitHub에서 확인한 코드의 blob SHA와 로컬 Git blob SHA가 일치한다.

- Git blob SHA: caa1246961d8dd67fdf6e0bf80bdd8c32834643b
- SHA-256: d99167c64d26798e5bc851c19e1a63ad00a63076ae15c99cf674cd058655391f
- 테스트: zero block, exact small values, packed byte count, thermal, queue, percentile, probability, invalid inputs.

~~~text
SYNTHETIC MODELS ONLY -- NOT RUBIN HARDWARE RESULTS
Ideal scaling group 16: MSE=0.071529
Ideal scaling group 32: MSE=0.153761
Ideal scaling group 64: MSE=0.294787
1B elements packed: 0.562500 GB
227 kW hypothetical all-liquid load, delta 5 K: 651.67 L/min
227 kW hypothetical all-liquid load, delta 10 K: 325.84 L/min
227 kW hypothetical all-liquid load, delta 15 K: 217.22 L/min
3-rack SU: 216 GPUs, 681 kW rack TDP sum
27 racks: 1944 GPUs, 6.129 MW rack TDP sum
FIFO arrival interval 12 ms: p50=10.0, p99=10.0 ms
FIFO arrival interval 10 ms: p50=10.0, p99=10.0 ms
FIFO arrival interval 8 ms: p50=108.0, p99=206.0 ms
Zero events in 3000 independent trials: p upper=0.00099808
Zero events in 1M independent trials: p upper=2.9957278e-06
Ran 8 tests
OK
~~~

## 9. 결론

NVIDIA가 경쟁력을 유지하려면 단순히 peak FP4 FLOPS를 높이는 것보다 CPU/accelerator/memory/network/software의 공동 설계와 공급 가능한 rack의 quality, SLA 및 reliability를 검증해야 한다. AMD와 TPU에 대한 비교 역시 actual workload의 포팅 및 운영 비용을 포함해야 한다. 이번 연구에서는 실리콘/소프트웨어/시설의 공개 사양과 재현 가능한 수치 모델을 확장했고 장비 실측 및 내부 정보는 미확인 상태로 남겼다.

## 참고 자료

- [V1] [NVIDIA Dynamo disaggregated serving](https://docs.nvidia.com/dynamo/latest/kubernetes/disaggregated-serving)
- [V2] [DCGM diagnostics](https://docs.nvidia.com/datacenter/dcgm/latest/learn/modules/dcgm-diagnostics.html)
- [V3] [DCGM CLI diagnostics](https://docs.nvidia.com/datacenter/dcgm/latest/reference/command-line-reference/dcgmi/dcgmi-diag.html)
- [V4] [Vera Rubin benchmarking and measurement](https://docs.nvidia.com/dccpu/vera-mn-perf-tuning-guide/measuring-performance.html)
- [V5] [AMD MI450X](https://www.amd.com/en/products/accelerators/instinct/mi400/mi450x.html)
- [V6] [AMD Helios](https://www.amd.com/en/products/rackscale-solutions/helios.html)
- [V7] [Google Cloud TPU7x Ironwood](https://docs.cloud.google.com/tpu/docs/tpu7x)
- [V8] [NVIDIA Rubin NVL72](https://www.nvidia.com/en-us/data-center/vera-rubin-nvl72/)
- [V9] [NVIDIA Xid errors](https://docs.nvidia.com/deploy/xid-errors/latest/introduction.html)
- [V10] [NCCL tests](https://github.com/NVIDIA/nccl-tests)
- [V11] [Compute Sanitizer](https://docs.nvidia.com/compute-sanitizer/ComputeSanitizer/)
