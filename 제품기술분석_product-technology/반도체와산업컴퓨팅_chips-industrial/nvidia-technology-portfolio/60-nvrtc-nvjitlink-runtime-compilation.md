# 60. NVIDIA NVRTC·nvJitLink — 런타임 CUDA 컴파일, device linking, LTO 및 cache 검증

기준일 2026-12-29. [목차](README.md). 공개 CUDA NVRTC/nvJitLink 13.5 documentation 기반 독립 compiler/runtime review. 실제 SDK, GPU code compilation/link/load/launch는 NOT_RUN. Synthetic manifest canonicalization과 cache-key separation을 CPU에서 시험했다.

## 1. Offline compilation과 runtime compilation

NVCC는 일반적인 offline CUDA compilation workflow의 compiler driver이다. NVRTC는 CUDA C++ source를 런타임에 처리하여 지원되는 device code artifact를 생성하는 library이다. 공개 13.5 guide [1]는 PTX/cubin 등 출력과 CUDA Driver API integration을 설명하며 GPU 없이 NVRTC compilation 자체를 실행할 수 있다고 명시한다. 그러나 GPU kernel 실행에는 compatible driver/device와 appropriate artifact가 필요하다.

nvJitLink는 GPU device code를 런타임에 link하여 linked cubin을 만드는 library이다. 지원 inputs에는 PTX, cubin, fatbin, host objects/libraries 및 LTO-IR 등 여러 format이 포함되며 version별 contract를 확인한다 [2].

~~~mermaid
flowchart LR
    A[Approved CUDA source] --> B[NVRTC compile]
    B --> C[Device-code artifact]
    D[Other compatible device artifacts] --> E[nvJitLink]
    C --> E
    E --> F[Linked cubin]
    F --> G[CUDA Driver module load]
    G --> H[Known-answer kernel execution]
~~~

각 stage의 성공 여부는 별개다. Compile success가 link success 또는 actual numerical correctness를 증명하지 않는다.

## 2. Artifact boundaries

| artifact | 개념 |
|---|---|
| CUDA C++ source | high-level program |
| PTX | virtual instruction representation |
| cubin | architecture-specific device binary |
| fatbin | container for device code variants |
| LTO-IR | link-time optimization용 intermediate representation |
| linked cubin | resolved device binary |
| module/function | runtime loaded artifact |

PTX와 native binary의 compatibility를 구분한다. Toolkit version, target architecture, actual device capability 및 driver compatibility를 공식 matrix에서 확인해야 한다. 새 SDK가 지원하는 모든 artifact가 기존 driver에서 실행되는 것은 아니다.

## 3. Runtime specialization

Compile-time-known shape, dtype, layout 및 algorithm choice로 kernel을 specialization할 수 있다. 예를 들어 matrix tile size 또는 element format이 고정될 때 compiler optimization과 runtime branch elimination이 가능할 수 있다. 하지만 shape variation이 많으면 compile cache가 커지고 first-use latency가 증가한다.

| stage | 비용 |
|---|---|
| source construction | host generation |
| compilation | first-use compile time |
| linking | module resolution/LTO |
| module load | runtime initialization |
| warm launch | repeated execution |
| cache management | identity and storage |

가상 compile+link cost 300 ms, generic kernel 2.0 ms, specialized kernel 1.4 ms라면 per-run saving=0.6 ms. Break-even N=300/0.6=500 runs. Actual setup, module load, queue, cache hit 및 GPU timing은 제외했다. 실제 NVRTC benchmark가 아니다.

## 4. Cache key와 reproducibility

동일 source라도 flags, header content, compiler version, target architecture, linked inputs 등이 달라지면 동일 binary를 기대할 수 없다.

권장 manifest field의 예:
~~~json
{
  "source_digest": "sha256-of-approved-source",
  "headers": ["dependency-digest"],
  "compiler": "exact-runtime-compiler-version",
  "arch": "selected-supported-target",
  "flags": ["ordered", "compiler", "arguments"],
  "linked_inputs": ["ordered-artifact-identities"],
  "linker": "exact-version",
  "schema_version": 1
}
~~~

Object key order는 canonicalize할 수 있지만 compiler flag order와 linked input order는 임의로 sort하면 안 된다. 같은 flag가 여러 번 나오거나 define/undef 순서가 중요한 경우 의미가 바뀔 수 있다.

[실행 코드](numerics_reference_lab.mjs)의 synthetic canonical JSON:
~~~text
{"arch":"sm_90","compiler":"example-1","flags":["-O2","-DTEST=1"],"headers":["sha-example"],"source":"synthetic kernel A"}
~~~

4개 assertions:
- object insertion order가 바뀌어도 canonical serialization 동일.
- target architecture 변경 시 key 변경.
- flag 배열 순서 변경 시 key 변경.
- header identity 변경 시 key 변경.

이 코드는 일반 canonicalization 교육 모델이다. 실제 compiler/cache를 실행하거나 cryptographic artifact verification을 제공하는 것이 아니다. Production에서는 typed schema, digest, authenticated provenance, atomic publication 및 verified access policy가 필요하다.

## 5. Build and launch qualification

~~~mermaid
flowchart TD
    A[Validate input manifest] --> B[Compile]
    B --> C{Success?}
    C -->|No| X[Record diagnostics and stop]
    C -->|Yes| D[Link]
    D --> E{Success?}
    E -->|No| X
    E -->|Yes| F[Check supported load target]
    F --> G[Load and run known-answer]
    G --> H[Validate result and record evidence]
~~~

Compilation error, link failure, unsupported target, load failure, launch failure와 numerical mismatch를 서로 구별한다. Diagnostics의 version과 stage를 기록하고 성공 결과만 cache하도록 policy를 설계한다.

## 6. Runtime compilation의 trust boundary

Compiler input은 application이 통제하는 승인된 code/template과 parameters로 제한해야 한다. 임의의 외부 code를 trusted process에서 실행하는 방식은 별도의 위험을 만든다. Compiler/linker/resource consumption, artifact provenance, authorization, cache permissions 및 dependency version을 독립 검토한다.

이 보고서는 GPU/driver exploit, compilation sandbox 우회, 공격용 payload 및 외부 시스템 code execution을 다루지 않는다. 실제 NVRTC/NVJitLink code compilation은 수행하지 않았다.

## 7. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| RC01 | version | exact compiler/linker/driver |
| RC02 | target | supported device/code format |
| RC03 | source | approved source/dependency digest |
| RC04 | compile | status and diagnostics |
| RC05 | linking | symbols/artifact compatibility |
| RC06 | cache canonicalization | deterministic metadata |
| RC07 | cache invalidation | flags/target/header change |
| RC08 | module load | documented compatibility |
| RC09 | execution | known-answer result |
| RC10 | cold/warm | compile/link/load/launch timing |
| RC11 | failure behavior | no invalid artifact reuse |
| RC12 | release | reproducible version and review |

## 8. 엔지니어링 결론

Runtime compilation은 GPU software의 specialization과 deployment flexibility를 높일 수 있지만 first-use latency, version coupling, artifact provenance 및 code correctness의 검증 부담도 추가한다. 실제 system validation에서는 compile→link→load→launch→compare를 분리해 증거를 남겨야 한다. 이번 PASS는 synthetic cache manifest의 logical separation에만 해당한다.

## 출처
- [1] [NVIDIA NVRTC 13.5 documentation](https://docs.nvidia.com/cuda/nvrtc/)
- [2] [NVIDIA nvJitLink 13.5 documentation](https://docs.nvidia.com/cuda/nvjitlink/)
