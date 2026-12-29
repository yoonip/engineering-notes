# Intel 기술 리뷰 VII-D — oneDNN 3.15·oneMKL·IPP·oneTBB, 수치 계산과 병렬 소프트웨어

기준일 2026-12-29. Intel 공식 developer documentation, UXL Foundation release 및 공개 프로젝트를 기준으로 한 독립적인 Principal Engineer 관점의 리뷰. 실제 Intel 내부 성능 자료, 물리 GPU, APX/AVX10.2 hardware 또는 Intel library를 설치하여 시험한 결과가 아니다. 이번 별도 JavaScript 모델은 일반적인 수치 연산 oracle을 검산하는 교육 자료이며 Intel library 자체를 실행한 것은 아니다.

## 1. 2026년 말 공개 소프트웨어 변화

| 구성 | 확인된 공개 근거 | 의미 |
|---|---|---|
| UXL oneDNN 3.15 | 2026-12-21 release [L1,L2] | Nova Lake, D-Series 및 다중 architecture 최적화 |
| Intel oneAPI DNN Library 2026.1 | 2026-10-15 release, 10-23 notes [L3] | matmul, quantized attention, Graph memory 관리 |
| oneAPI Toolkit 배포 변화 | 2027.0부터 Intel oneDNN을 toolkit에 포함하지 않는다고 공지 [L3] | 별도 배포 및 dependency 관리 필요 |
| oneMKL | 2026.2 getting-started, 2026.3 Fortran reference [L4,L5] | BLAS/LAPACK/FFT/sparse/RNG |
| Intel IPP | 2026 release notes [L6] | image/signal operations 및 AVX10 계열 지원 확장 |
| oneTBB | oneAPI 2026 release notes [L7] | parallel task scheduling, NUMA/hybrid resource control |

Intel 제품 버전 2026.1과 upstream oneDNN 3.15는 별도 릴리스 체계다. 서로 동일 binary라고 단정하지 않는다. oneAPI Toolkit에서 oneDNN을 제외하는 예정 변경은 프로젝트 종료 또는 standalone 배포 종료를 의미하지 않는다.

UXL oneDNN 3.15에서 기존 일부 Intel graphics 및 SSE4.1/AVX 대상의 specialized optimization이 제거되고 generic implementation이 유지된다고 릴리스 노트가 설명한다. 즉 기능 유지와 성능 유지가 서로 다른 문제다. 또한 특정 기존 API의 deprecation을 이미 삭제된 기능이라고 기술하지 않는다. 최신 release의 실제 지원 matrix를 확인한다.

## 2. 라이브러리 역할 분리

| 라이브러리 | 주요 문제 | 주요 데이터 및 결과 |
|---|---|---|
| oneDNN | neural network primitive/graph | tensor, convolution, attention |
| oneMKL | 수치 선형대수 및 과학 계산 | dense/sparse matrix, FFT, RNG |
| IPP | image/signal primitives | pixel/complex sample array |
| oneTBB | task-based parallel execution | task graph, scheduling, concurrency |

```mermaid
flowchart TD
  A[AI / HPC / vision application] --> N[oneDNN: neural primitives]
  A --> M[oneMKL: mathematical routines]
  A --> I[IPP: image and signal operations]
  A --> T[Task runtime and orchestration]
  N --> D[Supported CPU / GPU implementation]
  M --> D
  I --> C[Supported CPU implementation]
  T --> D
  D --> O[Reference-validated output]
  C --> O
```

개념도. 실제 framework가 항상 네 라이브러리를 모두 사용하거나 IPP/oneTBB가 GPU kernel을 직접 실행한다는 뜻이 아니다. 제품 및 API에 따라 CPU/GPU support, runtime 및 thread management가 다르다.

## 3. BLAS와 matrix multiplication

BLAS level 1은 vector, level 2는 matrix-vector, level 3은 matrix-matrix operations를 대표한다. GEMM은 C=alpha AB+beta C 형태의 general matrix product다. M×K와 K×N dense matrix의 dot products에서 곱셈 M*N*K, 덧셈은 각 dot에서 K−1회 발생한다. 일반적인 GEMM performance convention은 약 2MNK FLOP를 사용한다.

MODEL: square n=1024이면 약 2.147e9 FLOP. A/B/C 각각 FP32 n² elements이며, A와 B를 한 번 읽고 C를 한 번 저장하는 이상적 최소 traffic은 3×1024²×4=12 MiB. beta가 0이 아닌 경우 C read도 필요하다. 캐시 miss, write allocate, packing, actual memory movement는 추가된다.

Arithmetic intensity ideal upper estimate =2n³/(12n²)=n/6 FLOP/byte. n=1024이면 170.67 FLOP/byte. 모든 tile이 register/cache에 유지되고 최적 reuse를 달성한 실측 BW가 아니라 최소 data traffic 가정이다.

### 3.1 Blocking의 원리

```mermaid
flowchart LR
  A[A block] --> C[Register / cache tile]
  B[B block] --> C
  C --> P[Accumulation]
  P --> O[C output tile]
```

blocking은 A/B submatrix를 cache/register에 재사용하여 main memory traffic을 줄일 기회를 준다. 실제 tile 크기는 data type, cache capacity, register allocation, vector ISA, hardware matrix engine, thread topology 및 compiler에 의존한다. 일반적인 i-j-k traversal과 i-k-j 또는 blocked traversal의 결과가 같아도 FP addition order가 달라지면 rounding difference가 생길 수 있다.

검증 시 matrix shape, leading dimension, row/column-major layout, transposition, alpha/beta, padding, tail tile, zero-sized dimensions 지원 여부를 명시한다. 실제 API의 invalid-input 처리 계약을 확인하며 production 데이터를 변형하지 않는다.

## 4. Quantization과 oneDNN의 accuracy contract

Quantization은 real value를 적은 bit의 representation과 scale/zero-point로 근사하는 과정이다. 단순 symmetric quantization 예제:
- q=clamp(round(x/s),−127,127)
- x_hat=s×q
- scale s>0, per-tensor 또는 per-channel policy.

MODEL: x=[−1.0,−0.5,0.5,1.0], s=1/127에서 round-to-nearest. 최대 오차는 1/254≈0.00394이다. 실제 oneDNN quantized matmul, MXFP4 block format, FP8 encoding, grouped scales 및 saturation은 해당 spec과 API로 확인한다. 위 symmetric int8 모델을 MXFP4 또는 FP8 bit-level model이라고 부르지 않는다.

Integer dot product의 accumulator width도 중요하다. 예: signed symmetric int8의 |a_i b_i|≤127². K=4096이면 최악 절댓값 상한 66,064,384로 signed int32 범위 이내다. arbitrary K, zero point, bias, mixed signedness 및 intermediate overflow는 별도 분석한다.

### 4.1 Attention과 fusion

```mermaid
flowchart LR
  Q[Q] --> S[Q times K transpose]
  K[K] --> S
  S --> M[Scale and mask]
  M --> P[Stable softmax]
  P --> V[Multiply by V]
  X[V tensor] --> V
  V --> O[Output]
```

일반적인 scaled dot-product attention의 score matrix는 sequence length L의 self-attention에서 L×L 크기다. L=4096, FP32 score 한 matrix만 64 MiB. batch/head 수, mask 및 intermediate tensors가 추가된다. tiled/fused implementation은 intermediate materialization 및 memory traffic을 줄일 수 있다. 실제 algorithm의 memory scaling 및 numerical result는 library release와 graph implementation에 따르며, 모든 fused primitive가 동일 optimization을 제공하지 않는다.

Stable softmax는 max subtraction 후 exp를 계산하는 방식으로 finite large input에서 numerical overflow 위험을 줄인다. all-masked rows, infinities, NaN, empty shapes는 API 계약을 따른다. 이번 모델은 finite nonempty vector만 지원한다.

## 5. LAPACK 및 sparse solver

선형계 Ax=b에서 explicit inverse를 구하는 것과 factorization/solve를 활용하는 것은 수치 안정성과 비용 측면에서 다르다. LU, Cholesky, QR은 matrix의 성질 및 solver 목표에 맞게 선택한다. condition number가 크면 small input/rounding error가 solution에 크게 반영될 수 있다.

검증 기준의 예:
relative residual = norm(Ax-b)/(norm(A)norm(x)+norm(b)).
Residual이 작아도 ill-conditioned problem의 solution error가 작다고 보장되지 않는다. reference answer 또는 condition estimate가 필요하다.

Sparse CSR representation의 교육 산술: FP64 values 8B, int32 column index 4B, row pointers 4B. 1000×1000 matrix에 10,000 nonzero면 storage 10,000×12+1001×4=124,004B. Dense FP64는 8,000,000B. 실제 sparse performance는 nonzero distribution, index width, indirect access, locality, kernel 및 load balance에 의존한다. 64.5배 메모리 절약을 같은 비율의 속도 향상으로 해석하지 않는다.

## 6. FFT, signal processing, IPP

Discrete Fourier Transform은 N sample의 frequency representation을 계산한다. Direct DFT는 O(N²), 일반적인 radix-2 FFT는 O(N log₂N) arithmetic complexity를 활용한다. N=1024이면 direct pair count 1,048,576과 radix-2 stage butterfly count (N/2)log₂N=5120은 정의가 다른 operation counts이므로 그대로 speedup 배수라고 주장하지 않는다.

실무 검증: transform direction, normalization, complex layout, stride, in-place/out-of-place, supported dimensions, FP precision. Known sinusoid와 impulse에 대한 expected spectrum, forward/inverse round-trip, energy relation을 독립 reference로 확인한다.

IPP 2026 release notes [L6]에서 signal length를 64bit로 확장한 여러 API와 image operation 변경을 확인했다. 32bit length를 사용하는 wrapper에서 size truncation이 발생하지 않도록 boundary validation을 하고, image border behavior, stride 및 channel layout을 reference와 비교한다. 큰 데이터 지원을 실제 2³¹개 이상 allocation이 모든 시스템에서 가능하다는 의미로 해석하지 않는다.

## 7. oneTBB 및 thread oversubscription

Task-based parallel runtime은 thread 수와 task 수를 분리한다. 여러 library가 자체 thread pool을 운영할 경우 oversubscription이 생길 수 있다. 예: 16 physical cores에서 외부 worker 8개가 각각 8-thread inner region을 동시 실행한다면 64 runnable threads를 만들 가능성이 있다. 실제 scheduler가 nested parallelism을 제한하거나 team을 공유하면 다를 수 있다. Runnable count, CPU affinity, task duration, NUMA placement, synchronization and wall time을 확인한다.

Amdahl law MODEL: serial fraction 10%, 16-way ideal parallelism → 1/(0.1+0.9/16)=6.4배. communication, work stealing, memory BW, load imbalance 제외. core count만으로 속도를 예측하지 않는다.

## 8. 라이브러리 qualification (20개 PROPOSED)

| ID | 검증 | evidence |
|---|---|---|
| L01 | version/provenance | release tag and artifact |
| L02 | API/ABI support | documented interface |
| L03 | actual backend | CPU/GPU/dispatch record |
| L04 | GEMM small exact case | independent oracle |
| L05 | rectangular/tail shapes | output and boundaries |
| L06 | layout/strides | correct interpretation |
| L07 | alpha/beta semantics | reference result |
| L08 | FP rounding | declared tolerance |
| L09 | quantization | scale/zero-point correctness |
| L10 | accumulator bounds | supported types and range |
| L11 | softmax finite stress | normalized reference |
| L12 | fused vs unfused | numerical equivalence |
| L13 | linear solver | residual and condition |
| L14 | sparse representation | indices and reference |
| L15 | FFT | spectrum and round-trip |
| L16 | image border/format | golden image |
| L17 | threading | concurrency and repeatability |
| L18 | perf | warmup, data movement, p99 |
| L19 | release regression | prior vs candidate |
| L20 | evidence | hardware/software/input and failures |

[실행 코드](intel-portfolio-vii-20261229-model.mjs) 및 [결과](intel-portfolio-vii-20261229-model-results.json)에서는 작은 GEMM, matmul blocking, int8 quantization, stable softmax, DFT 및 FFT, sparse storage와 Amdahl 산술을 검산한다. 이 검사는 자체 JavaScript 구현이며 oneDNN/oneMKL의 실제 API, GPU 또는 future ISA를 시험하지 않는다.

## 출처 (2026-12-29)
- [L1 UXL oneDNN upstream release notes](https://github.com/uxlfoundation/oneDNN/releases), v3.15.
- [L2 Phoronix, 2026-12-21, oneDNN 3.15](https://www.phoronix.com/news/Intel-oneDNN-3.15).
- [L3 Intel DNN Library 2026 release notes](https://www.intel.com/content/www/us/en/developer/articles/release-notes/onednn/2026.html).
- [L4 oneMKL 2026.2 getting started](https://www.intel.com/content/www/us/en/docs/onemkl/get-started-guide/2026-2/overview.html).
- [L5 oneMKL 2026.3 Fortran reference](https://www.intel.com/content/www/us/en/docs/onemkl/developer-reference-fortran/2026-3/overview.html).
- [L6 Intel IPP 2026 release notes](https://www.intel.com/content/www/us/en/developer/articles/release-notes/ipp/2026.html).
- [L7 Intel oneAPI Toolkit 2026 release notes](https://www.intel.com/content/www/us/en/developer/articles/release-notes/oneapi-toolkit/2026.html).

실제 Intel library 실행과 vendor performance regression은 수행하지 않았다. 알고리즘 oracle과 제품 지원 상태를 분리하여 기술했다.
