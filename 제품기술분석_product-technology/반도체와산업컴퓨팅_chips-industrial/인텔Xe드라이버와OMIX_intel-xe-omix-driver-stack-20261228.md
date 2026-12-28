# Intel 기술 리뷰 VI-C — Xe KMD·OMIX 0.5.0·Level Zero·GPU driver qualification

2026-12-28 기준. Intel GPU software architecture, 공개 Linux kernel 문서와 upstream runtime을 중심으로 한 독립 engineering lead 리뷰. 이전 oneAPI/OpenVINO 및 D270 분석과 달리 kernel/user-mode boundary, memory lifecycle, compatibility 및 release engineering에 집중한다. 실제 Intel GPU 장비 또는 driver build를 시험하지 않았다.

## 1. 2026년 OMIX 공개 이력

Intel Open Middleware Xe(OMIX) release index [G1]의 확인 시점:

| 버전 | 출시일 |
|---|---|
| 0.1.0 | 2026-06-08 |
| 0.2.0 | 2026-06-26 |
| 0.3.0 | 2026-08-05 |
| 0.4.0 | 2026-09-08 |
| 0.4.1 | 2026-10-14 |
| 0.5.0 | 2026-11-05 |

OMIX는 GPU compute stack 및 관련 AI/HPC components의 배포·검증 구성을 제공한다. 제품 전체에 동일 지원을 가정하지 않는다. Intel PyTorch 2.16 prerequisites [G2]의 OMIX 검증 목록은 Arc Pro B50/B60/B65/B70, Ubuntu 24.04 및 26.04에 한정된다. 해당 guide의 지원 범위는 다른 OMIX 사용 사례나 미래 D270의 지원 범위를 뜻하지 않는다. 2.14 문서의 experimental 표기와 2.16 문서의 변경은 서로 다른 버전의 안내로 다룬다. 최신의 정확한 release notes를 확인해야 한다.

## 2. Software stack의 책임

```mermaid
flowchart TD
  A[PyTorch / vLLM / compute app] --> M[Framework middleware and libraries]
  M --> S[SYCL / Level Zero / OpenCL]
  S --> U[Compute Runtime / user-mode driver]
  U --> K[Linux DRM Xe KMD or supported i915]
  K --> F[GPU firmware and scheduling]
  F --> D[GPU execution and memory]
  D --> R[Results and supported telemetry]
```

[G3,G4,G5]의 공개 역할 설명을 참고한 개념도다. application API, compiler, runtime, kernel driver, firmware, hardware는 별개 component이며 compatibility contract가 필요하다.

| 계층 | 역할 | 실패 시 관측 |
|---|---|---|
| framework | model op and tensors | unsupported op / wrong result |
| compiler | kernel generation | compilation or numerical mismatch |
| user runtime | discovery, allocation, submission | runtime status, version |
| KMD | memory, scheduling, device | kernel log, device status |
| firmware | device control where applicable | version, approved telemetry |
| hardware | execution and data movement | output, RAS, power/thermal |

Intel compute-runtime의 public NEO repository [G6]는 Level Zero/OpenCL compute API 지원에 초점을 둔다. Mesa graphics stack, media driver, compiler 및 runtime은 서로 독립적으로 version이 진화할 수 있다.

## 3. Xe와 i915를 어떻게 구분하는가

[G4,G5]의 hardware matrix는 신형 Xe2/Xe3용 Xe kernel driver와 기존 i915 기반 product를 구분하고, Max/Flex의 특정 지원 경로에 별도 DKMS가 필요할 수 있음을 설명한다. 실제 driver choice는 GPU PCI ID, kernel distribution, firmware, official support status와 product에 의존한다.

Initial/experimental support는 안정된 기본 활성화와 다르다. vendor kernel의 backport 때문에 upstream version number만으로 지원 상태를 확정하지 않는다. 이 글은 force-probe 또는 비지원 hardware 활성화 방법을 제공하지 않는다. 정상 supported configuration에서의 qualification을 목표로 한다.

정상 inventory(소유한 시스템): lspci -nn으로 GPU PCI ID, uname -r로 running kernel, 배포판의 공식 package inventory 및 driver documentation으로 component versions를 확인한다. 다른 장비에 접속하거나 device control을 변경하지 않는다.

## 4. GPU memory management와 residency

Linux Xe documentation [G7]은 memory management, map/migrate layer, execution queue, command submission, runtime power management 및 device coredump 등의 독립 문서들을 제공한다. 아래는 일반적인 GPU resource lifecycle이다.

```mermaid
flowchart LR
  A[Application allocates buffer] --> U[Runtime resource object]
  U --> V[Supported GPU virtual address mapping]
  V --> Q[Queued compute work]
  Q --> E[Execution]
  E --> F[Completion synchronization]
  F --> H[Host consumes validated result]
  H --> R[Resource release]
```

GPU virtual address mapping과 CPU virtual address는 같을 필요가 없다. unified API가 물리적 unified memory 또는 무비용 이동을 보장하는 것은 아니다. placement, residency, device/local memory, system memory, migration, fence/dependency, CPU-device ownership이 중요하다.

MODEL: 16GiB data를 effective host-device 50GB/s로 한 번 옮기면 약343.6ms. kernel 20ms라면 copy+kernel 단순 합 363.6ms. resident data로 10회 kernel 실행하면 343.6+200=543.6ms, 매번 복사한다면 3636ms. 실제 transfer/compute overlap, output copy, data modification, allocation, queue가 추가된다. 이는 D270 실측이 아니다.

### 4.1 Allocation/queue qualification

| 대상 | 요구 계약 |
|---|---|
| allocation | correct size, documented alignment, lifetime |
| mapping | supported resource type and access semantics |
| dependency | consumer reads completed producer data |
| queue | supported ordering and completion |
| copy | reference checksum |
| compute | numerical oracle / exact integer output |
| teardown | resources released after completion |
| pressure | supported OOM/failure behavior |

보안 우회, 임의 address mapping, kernel/firmware exploit, 다른 process에 대한 probing은 다루지 않는다. 정상 API 계약과 synthetic workload에서 correctness를 검증한다.

## 5. Device lifecycle 및 recovery

GPU workload는 submission→queued→running→completion 또는 documented error 상태로 변한다. completion이 성공했다고 모델 전체 정확성이 보장되지는 않는다. application reference 및 independent output check가 필요하다.

```mermaid
stateDiagram-v2
  [*] --> Submitted
  Submitted --> Queued
  Queued --> Running
  Running --> Completed
  Running --> ReportedError
  Queued --> ReportedError
  Completed --> Validated
  ReportedError --> EvidencePreserved
```

실제 Xe job scheduler의 내부 state machine이 아니라 검증 관점의 state model이다. timeout이 발생하면 로그, model/input, driver/firmware version, run ID, partial results를 먼저 보존한다. 승인된 recovery 정책을 적용하고 이전 실패를 새 PASS로 덮어쓰지 않는다. device coredump 및 wedging은 kernel docs의 지원 기능 범위에서 해석하며, 임의 fault 발생 방법은 제공하지 않는다.

## 6. Container 및 reproducible release engineering

OMIX Linux installation guide [G8]는 지원 OS별 bare metal package 및 container 경로를 안내한다. Container image가 user-space version을 고정할 수 있어도 host kernel/driver, firmware, device availability, permissions 및 shared resources는 host에 의존한다. 동일 tag가 immutable artifact임을 보장하지 않으므로 digest, package version 및 framework commit을 기록한다.

| manifest 필드 | 목적 |
|---|---|
| OS and kernel | host support |
| GPU SKU, PCI ID, firmware | device support |
| KMD/UMD release | compatibility |
| OMIX/component versions | reproducible stack |
| framework / model artifact digest | workload identity |
| precision and input shape | comparable correctness |
| container digest if used | deployment reproducibility |
| actual device and backend | verify execution path |
| test dataset/reference version | result oracle |

Release candidate는 known-good baseline을 유지하고 한 변경씩 비교한다. unsupported configuration은 제품 FAIL 대신 HOLD로 기록한다. automatic retries는 최초 실패를 숨기지 않도록 금지하거나 attempt별로 명시한다.

## 7. 정상 compute smoke test 예시 (미실행)

PyTorch의 XPU API가 지원되는 환경에서 소유한 local machine으로 단순 integer computation을 검증하는 예제다. driver installation, security setting 변경은 하지 않는다.

```python
import torch

if not hasattr(torch, "xpu") or not torch.xpu.is_available():
    raise SystemExit("HOLD: supported XPU unavailable")
a = torch.arange(4096, dtype=torch.int32)
expected = a * 3
x = a.to("xpu")
y = x + x + x
torch.xpu.synchronize()
actual = y.cpu()
if not torch.equal(actual, expected):
    raise SystemExit("FAIL: integer result mismatch")
print("PASS: 4096 elements", torch.__version__)
```

실제 지원 PyTorch 및 driver를 갖춰야 하며 이번 작업에서 실행하지 않았다. 이 test는 작은 integer operation과 copy의 정상 동작만 확인한다. GPU memory bandwidth, FP8 correctness, RAS 또는 kernel implementation 전체를 검증하지 않는다.

## 8. Qualification matrix (18개)

| ID | 시험 | evidence |
|---|---|---|
| G01 | supported inventory | product support matrix |
| G02 | driver/runtime match | exact versions |
| G03 | device enumeration | actual runtime device |
| G04 | small integer smoke | exact reference |
| G05 | FP numerical | tolerance and data |
| G06 | host-device copy | checksum |
| G07 | supported allocation sizes | allocation and reference |
| G08 | dependency | producer/consumer correctness |
| G09 | queue concurrency | completed jobs and output |
| G10 | memory pressure | documented status and no unexplained loss |
| G11 | kernel compilation | version and operation support |
| G12 | explicit backend | actual device |
| G13 | end-to-end perf | transfer/kernel/wall timing |
| G14 | power and thermal | scope and reference |
| G15 | approved restart | known-good result |
| G16 | endurance | errors and duration |
| G17 | upgrade regression | baseline vs candidate |
| G18 | release manifest | immutable artifact references |

모두 PROPOSED. 이번 문서는 실제 GPU driver bug의 존재를 주장하거나 exploit reproduction을 제공하지 않는다. 검증 리드의 역할은 서로 다른 component 사이에서 발생한 기능·성능 문제를 재현 가능한 정상 workload와 정확한 version matrix로 분리하는 것이다.

## 출처 (2026-12-28)
- [G1 Intel OMIX release index](https://dgpu-docs.intel.com/overview/release-notes/OMIX.html)
- [G2 Intel PyTorch 2.16 prerequisites](https://www.intel.com/content/www/us/en/developer/articles/tool/pytorch-prerequisites-for-intel-gpu/2-16.html)
- [G3 Intel AI software stack architecture](https://dgpu-docs.intel.com/overview/architecture/intel-ai-software-stack-architecture.html)
- [G4 hardware support matrix](https://dgpu-docs.intel.com/overview/hardware-table.html)
- [G5 Xe KMD GPU matrix](https://dgpu-docs.intel.com/overview/supported-hardware/xe-driver-gpus.html)
- [G6 Intel compute-runtime source](https://github.com/intel/compute-runtime/)
- [G7 Linux DRM Xe docs](https://docs.kernel.org/gpu/xe/index.html)
- [G8 OMIX Linux installation guide](https://dgpu-docs.intel.com/getting-started/omix-installation/linux.html)

공개 문서의 제품별 지원 조건을 우선한다. standalone GPU benchmark, compiler build, 실제 hardware measurement는 미수행.
