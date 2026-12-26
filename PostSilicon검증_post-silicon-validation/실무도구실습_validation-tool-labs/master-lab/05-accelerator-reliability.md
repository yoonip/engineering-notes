# 05. GPU/NPU·RAS·신뢰성·시스템 검증

[목차](README.md)

## 1. Accelerator validation은 AI 모델 실행만이 아니다

~~~mermaid
flowchart LR
  A["Reference tensor / workload"] --> S["Runtime / compiler"]
  S --> Q["Command queue / DMA"]
  Q --> N["Accelerator cores / memory"]
  N --> C["Completion / IRQ"]
  C --> V["Golden comparison + latency"]
  N --> P["Power / temperature / RAS"]
  P --> V
~~~

CPU 또는 검증된 reference와 동일 입력의 output을 비교한다. host runtime, driver, queue ownership, IOMMU/virtual memory, cache/DRAM, scheduler, accelerator IP와 firmware가 관여한다. 특정 vendor의 toolkit은 지원 hardware/driver에만 적용 가능하다. 보드에 GPU/NPU가 없으면 software reference와 test harness를 먼저 검증하고 실제 chip 시험을 BLOCKED로 구분한다.

## 2. Reference 비교의 설계

| 데이터 | 비교 기준 | 주의 |
| --- | --- | --- |
| integer / exact arithmetic | bit-exact (사양에 따름) | signedness/overflow/saturation |
| floating point | documented atol/rtol, ULP 정책 | NaN/Inf/zero, rounding mode |
| quantized inference | scale, zero-point, accumulator, saturation | calibration set, conversion |
| tensor shape/layout | shape/dtype/stride/layout | transpose, padding, broadcasting |
| end-to-end task | accuracy 및 latency/throughput | 모델 버전·dataset·preprocessing |

~~~python
import math

def match(expected, observed, atol, rtol):
    if not all(map(math.isfinite, (expected, observed, atol, rtol))):
        return False
    if atol < 0 or rtol < 0:
        raise ValueError("invalid tolerance")
    return abs(observed - expected) <= atol + rtol * abs(expected)
~~~

이것은 교육용 scalar 비교이며 tensor 전체를 검사하거나 실제 GPU를 실행하지 않는다. 제품의 tolerance 및 NaN/Inf policy를 먼저 정한다. 동일 runtime을 reference로 사용하면 common-mode bug를 놓칠 수 있어 가능한 독립 implementation과 known-answer tests를 사용한다.

## 3. 실제 공개 도구 및 지원 조건

| 생태계 | 도구 | 역할 |
| --- | --- | --- |
| NVIDIA | nvidia-smi, DCGM | 지원 GPU health/telemetry/diagnostics |
| NVIDIA | Compute Sanitizer | 지원 CUDA 실행의 memory/race/sync 오류 |
| NVIDIA | Nsight Systems / Compute | CPU/GPU timeline, kernel metrics |
| AMD | ROCm, rocminfo, AMD SMI, ROCprofiler-SDK | 지원 AMD device 상태/trace |
| Intel | oneAPI, VTune | 지원 CPU/GPU analysis |
| OpenCL / Vulkan | 해당 loader/tools, validation layers | API/driver 기능의 일부 |
| runtime | ONNX Runtime, OpenVINO, TensorRT | 지원 backend의 reference/성능 비교 |
| workload | MLPerf Inference, GEMM/conv kernels | 지정 workload 및 benchmark rules |

~~~bash
# 지원 NVIDIA GPU/driver에서만
# nvidia-smi --query-gpu=name,temperature.gpu,power.draw --format=csv
# compute-sanitizer --tool memcheck ./cuda_app
# 지원 ROCm 환경에서만
# rocminfo
~~~

GPU profiler의 clock/driver configuration 및 profiler overhead를 기록한다. thermal throttling, memory pressure, queue backlog, NUMA 배치를 함께 분석한다. 자체 Tesla inference ASIC에 NVIDIA 도구가 그대로 적용된다고 말하지 않는다. 사내 IP의 firmware/diagnostic access는 실제 권한과 사양이 있어야 한다.

## 4. System-level performance characterization

평균 throughput만 보고 PASS하지 않는다. p50/p95/p99/max, failure/timeout count, input distribution, queue depth, working set, warmup, repetitions, affinity, clock/temperature, power boundary를 기록한다.

~~~bash
python3 evidence.py latency examples/latency.csv
~~~

예제 6개 기록 중 성공 4개, timeout 1, error 1이다. 성공의 nearest-rank p50=12 us, p95/p99=100 us, 평균 34.25 us. 작은 sample에서 p99가 max와 같을 수 있다. 실패는 percentile에서 제외되지만 분모 및 별도 error count를 기록한다. success-only latency와 전체 요청의 완료율은 다른 지표이다. 테스트 완료율/허용 p99 기준은 제품 요구사항에서 지정한다.

## 5. RAS와 오류 복구

Reliability, Availability, Serviceability는 제품의 오류 감지, 격리, 회복 및 서비스 가능성과 연결된다. correctable/uncorrectable memory error, machine check, watchdog, firmware panic, PCIe AER, IOMMU fault, GPU reset 등은 서로 다른 이벤트다.

| 이벤트 | 관측 | 복구 확인 |
| --- | --- | --- |
| ECC CE | EDAC/rasdaemon/controller log | counter, address/channel, workload accuracy |
| ECC UE | kernel panic/error, firmware event | containment, safe state, data impact |
| DMA timeout | driver state, queue, IRQ/AER | engine quiesced, buffers not reused early |
| IOMMU fault | fault address/requester/access | mapping/ownership, isolation |
| thermal throttle | actual temperature/frequency | safe limits, performance under load |
| warm reset | boot ID, retained state | re-enumeration, fresh completion, data |

counter delta는 reset 및 wrap를 구분한다. before=255,after=2, 8-bit counter이며 그 사이 최대 한 번 미만의 full modulus 증가가 보장된다면 delta=3. counter width/epoch가 없고 감소했다면 reset 또는 unknown wrap으로 처리한다. 한 번의 차이를 고장 원인으로 확정하지 않는다. fault injection은 지원 test environment와 승인된 복구 절차가 있어야 한다.

## 6. Soak·회귀·통계

~~~mermaid
flowchart LR
  B["Known-good baseline"] --> W["Repeat approved workloads"]
  W --> C["Check result + time + telemetry"]
  C --> F{"First failure?"}
  F -- no --> W
  F -- yes --> S["Preserve raw evidence"]
  S --> R["Approved recovery and separate rerun"]
~~~

실험 반복 횟수는 실제 기록된 iteration 수로 계산한다. 미실행 건을 성공으로 채우지 않는다. 1,000회 성공해도 field failure rate/MTBF를 자동 증명할 수 없다. 독립성, sample/unit 수, 시험 시간, exposure conditions, statistical model을 확인한다. CI smoke, feature regression, boundary test, stress, soak, destructive recovery, qualification을 서로 다른 test tiers로 관리한다.

## 7. ATE / SLT correlation과 FA 전달

동일 unit에서 ATE parametric/functional bin과 SLT workload failure를 매칭할 때 lot/wafer/site/socket/test-program version, timestamp, condition, retest policy를 보존한다. 수율 = good units/tested units로 정의할 경우 재시험 포함 여부와 denominator를 명시한다. 양산 데이터는 고객/회사 승인 및 익명화 필요. 학습 보드에서는 데이터 파서 및 통계 모델을 검증할 수 있지만 실 wafer 수율이나 physical defect localization을 대신할 수 없다.

공식 자료: [NVIDIA Compute Sanitizer](https://docs.nvidia.com/compute-sanitizer/ComputeSanitizer/), [Nsight](https://developer.nvidia.com/nsight-tools), [ROCm](https://rocm.docs.amd.com/), [ONNX Runtime](https://onnxruntime.ai/docs/), [MLPerf](https://mlcommons.org/benchmarks/inference/), [Linux RAS](https://docs.kernel.org/admin-guide/ras.html).

호스트 지연 분석과 counter/BER 단위 테스트는 실제 수행했다. 실제 accelerator, stress/soak, ECC fault injection, ATE/FA는 이번에 실행하지 않았다.
