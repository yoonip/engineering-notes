# AMD 기술 심화 9 — FP8·MXFP4·MFMA·ZenDNN 6.1: AI 수치 연산과 성능 검증
> 조사일 2026-12-28. 공개 AMD 문서와 일반 수치해석을 연결한 독립 engineering review. 제조사 reported speedup, 교육 모델, 실제 장비 측정을 구분한다. 이번 문서에서는 GPU/EPYC 실물이나 ZenDNN benchmark를 신규 실행하지 않았다.
> [GPU 실행 구조와 LLVM](AMD_심화_04_ROCm_Compiler_GPU_Runtime.md) · [CDNA5 및 Hyperloom 발표](AMD_2026-12-28_기술리더십리뷰.md)

## 1. 정밀도는 성능과 정확도를 공동 설계하는 인터페이스다
AI accelerator는 같은 silicon area와 memory BW에서 더 많은 데이터를 처리하기 위해 낮은 precision을 사용한다. 그러나 저장 형식, 실제 multiply 형식, accumulation 형식, output 형식은 별개다. 4-bit weights를 저장하더라도 실행 중 unpack/dequantization이 필요하거나 8/16-bit 연산으로 변환될 수 있다. 제품의 TOPS/FLOPS를 software graph 전체의 throughput으로 그대로 해석하지 않는다.

| 형식 | bit width | sign/exponent/fraction (floating) | 주요 trade-off |
|---|---:|---|---|
| FP64 | 64 | 1/11/52 | 수치 정밀도, 큰 traffic |
| FP32 | 32 | 1/8/23 | 일반 수치 reference |
| BF16 | 16 | 1/8/7 | FP32와 비슷한 exponent range, 낮은 fraction precision |
| FP16 | 16 | 1/5/10 | 좁은 exponent range, BF16보다 많은 fraction bits |
| FP8 E4M3 | 8 | 1/4/3 | range보다 precision 비중 |
| FP8 E5M2 | 8 | 1/5/2 | range 확대, fraction precision 감소 |
| FP6 | 6 | E2M3 또는 E3M2 등 | block scaling, operator support |
| FP4 E2M1 | 4 | 1/2/1 | 매우 작은 표현 집합, scale 중요 |
| INT8/INT4 | 8/4 | 정수 | scale/zero point, accumulator |

IEEE FP32/FP64/FP16과 OCP FP8/FP4는 NaN/Inf, subnormal, exponent bias 등의 규칙이 서로 다르다. 이 표는 bit allocation만 정리한다. 특정 architecture에서 모든 dtype instruction을 지원하거나 동일한 rate로 처리한다고 가정하지 않는다.

## 2. Floating-point rounding과 오차

정상 finite binary floating-point 값의 교육 표현: (-1)^s × (1+fraction/2^m) × 2^(exponent-bias). exponent zero 또는 특수 exponent에는 다른 규칙이 적용될 수 있다. RNE(round to nearest, ties to even)는 midpoint에서 even significand를 선택하는 대표 rounding mode이다.

예시 FP32 1.0과 그 바로 위 representable 값 사이 간격은 2^-23. BF16은 2^-7, FP16은 2^-10. 1.0 근처의 spacing이고 전체 수치 범위에서 같은 absolute spacing인 것은 아니다.
- cancellation: 가까운 두 값의 차를 계산할 때 relative error가 커질 수 있다.
- overflow: 표현 가능한 magnitude를 초과.
- underflow: 작은 값이 subnormal 또는 0으로 표현될 수 있음.
- accumulation: 많은 작은 term을 더하면 summation order에 따라 rounding error가 달라짐.
- FMA: multiply/add의 intermediate rounding을 줄일 수 있음.

가상 합산 [1e20, -1e20, 1]과 [1e20, 1, -1e20]은 제한된 정밀도에서 다른 결과를 낼 수 있다. 이는 hardware malfunction이 아니라 floating-point semantics와 reduction order를 이해해야 하는 사례이다.

### 2.1 검증 metric
| metric | 식/의미 | 주의 |
|---|---|---|
| max absolute error | max(abs(ref-out)) | 값 크기 차이에 민감 |
| relative error | abs(diff)/max(abs(ref), epsilon) | zero 주변의 epsilon 명시 |
| RMSE | sqrt(mean(diff²)) | 큰 outlier 영향 |
| cosine similarity | dot(ref,out)/(norms) | scale 오차에 둔감 |
| ULP | 동일 dtype representable spacing 기준 | NaN/zero/subnormal 규칙 |
| task metric | accuracy/perplexity/retrieval score | evaluation dataset, CI |

Reference dtype와 application 요구에 따라 metric을 조합한다. 단일 cosine similarity가 높아도 critical output이 틀릴 수 있다. NaN/Inf의 수와 위치를 별도로 확인한다.

## 3. AMD CDNA3와 CDNA4의 FP8 encoding 차이
AMD ROCm matrix core blog [1] 및 HIP FP8 문서 [2]는 FNUZ와 OCP 형식을 구분한다.
- CDNA3: FNUZ 변형(E4M3FNUZ, E5M2FNUZ)을 사용하는 설명.
- CDNA4: OCP E4M3FN 및 E5M2 형식 사용 설명.
- FNUZ는 unsigned zero 및 별도 NaN/finite 규칙을 갖는다. OCP의 E4M3FN과 E5M2 역시 특수값 처리가 동일하지 않다.
동일 8-bit payload를 다른 FP8 variant로 reinterpret하면 numeric meaning이 달라질 수 있다. 단순 binary copy를 format conversion으로 간주하지 않는다. 실제 최신 CDNA/RDNA target과 ROCm release의 support matrix를 확인한다.

~~~mermaid
flowchart LR
 A["Source tensor / dtype metadata"] --> C["Scale and numeric conversion"]
 C --> B["Target encoding + layout"]
 B --> M["Matrix operation / accumulation"]
 M --> O["Output dtype / scale"]
 O --> V["Reference and task metric"]
~~~

## 4. Microscaling: MXFP4·MXFP6·MXFP8
AMD 공개 quantization blog [3]과 hipBLASLt 10.2.0 문서 [4]는 block 단위로 scale을 공유하는 구조를 설명한다. MXFP4의 E2M1 element는 가령 양의 표현 가능한 값 집합 {0,0.5,1,1.5,2,3,4,6} 및 음수 대응 값을 갖는다. E8M0은 scale을 위한 exponent-only 형식이며 element FP8과 다른 역할이다.

~~~mermaid
flowchart TD
 I["Tensor values"] --> B["Partition into blocks (e.g. 32 values)"]
 B --> S["Derive shared scale"]
 S --> N["Normalize / clip / round"]
 N --> Q["Packed FP4 or FP8 elements"]
 S --> M["Scale metadata"]
 Q --> G["Block-scaled GEMM"]
 M --> G
 G --> O["Accumulate / output / quality check"]
~~~

교육 예시 block [0.0, 0.3, 1.0, 2.2, 5.5]에서 scale=1이라고 가정하면 nearest E2M1 values는 [0,0.5,1,2,6]. scale=1은 수동으로 정한 예시이고 실제 AMD quantizer의 scale selection algorithm이 아니다. companion code는 fixed scale 및 nearest rounding의 간단한 모델이며 midpoint tie rule은 smaller magnitude 선택으로 명시한다; OCP bit-exact converter 또는 AMD GPU instruction emulator가 아니다.

### 4.1 Metadata overhead를 계산한다
32 FP4 elements = 16 bytes + 1 byte E8M0 scale =17 B. 유효 저장 4.25 bits/element, FP16 대비 이상적 16/4.25≈3.7647× compression. MXFP8은 32+1=33 B, 8.25 bits/element, FP16 대비 약1.9394×. Padding/alignment/allocator, tensor metadata 및 scale transfer는 제외한다.

| 모델 (가정) | 7B params raw weight only | 단위 |
|---|---:|---|
| FP32 | 28 | GB |
| BF16 / FP16 | 14 | GB |
| FP8 without scale | 7 | GB |
| FP4 without scale | 3.5 | GB |
| MXFP4 ideal block metadata | 3.71875 | GB |

KV cache, activations, optimizer state, workspace, packing, model architecture 및 runtime reserve를 포함한 실제 memory footprint는 더 크다. 7B는 7×10^9 scalar parameters라는 예시다.

### 4.2 Block size와 outlier
큰 scale을 만드는 outlier 하나가 있으면 같은 block의 작은 values가 0으로 round될 수 있다. 더 세분화된 scale은 오류를 줄일 가능성이 있지만 metadata와 load complexity가 증가한다. tensor-wise, channel-wise, group/block-wise scaling은 distribution에 따라 선택한다. outlier-sensitive layers만 높은 precision에 남기는 mixed precision도 고려한다.
실제 AMD GPU의 block-scaled MFMA와 hipBLASLt는 지원 dtype, alignment, transpose, epilogue, shape에 제약이 있다.[4] 임의 block size/scale format을 해당 hardware가 지원한다고 가정하지 않는다.

## 5. Matrix Core와 MFMA: dot product를 하드웨어에 매핑한다
MFMA(Matrix Fused Multiply-Add)는 AMD의 지원 matrix instructions 계열이다. AMD 공개 CDNA3/CDNA4 자료 [1]는 wavefront의 register operands와 matrix tile 연산을 연결한다. 실제 tile layout, lane mapping, instruction latency는 target의 공개 ISA 및 programming guide를 확인한다.

C=AB의 단순 16×16×16 tile 예시: 2×16×16×16=8192 FLOP(곱/합 각각 1 operation). FP16 A/B tile 각각 512 B이고 FP32 C tile 1024 B라면 최소 read/read/write=2048 B. 8192/2048=4 FLOP/B. 더 큰 K, tile reuse, cache residency, epilogue의 영향이 있다. 실제 instruction count나 특정 MFMA throughput으로 해석하지 않는다.

~~~mermaid
flowchart LR
 A["A tiles + scales"] --> R["Register / local memory reuse"]
 B["B tiles + scales"] --> R
 R --> M["Matrix multiply / accumulation"]
 M --> C["Accumulator tile"]
 C --> E["Epilogue: bias / activation / cast"]
 E --> O["Output tensor"]
~~~

검증: non-multiple tile shape, stride/layout, transpose, alpha/beta, accumulation overflow, scale shape/alignment, mixed dtype, output rounding, fused epilogue. Integer accumulation에서는 input product 및 sum의 최대 범위를 확인해야 한다. 가상의 signed int8 [-128,127], worst absolute product 16384, K=4096이면 67,108,864로 signed int32 max보다 작다. 실제 signed/unsigned, zero point, accumulator behavior 및 K가 바뀌면 계산을 다시 한다.

## 6. hipBLASLt 1.5.0 및 ROCm 10.2.0의 설계 관점
공개 [4][5][6]은 matrix layout/descriptor, algorithm selection, workspace, precision, scale mode, epilogue를 다룬다. 단일 GEMM 성능보다 entire inference graph가 중요하다.
- Tensor scale: tensor 전체가 scale을 공유.
- Outer vector scale: row/column 수준의 scale을 적용하는 선택지.
- Block scale: 32-element block과 E8M0 scale 등 지원되는 조합.
- Fused epilogue: bias/activation 등의 intermediate memory traffic을 줄일 수 있음.
- Algorithm/workspace: shape/dtype/transpose 및 available memory에 맞는 선택.
ROCm의 10.2.0 precision support 표는 각 library의 지원 범위가 다르다고 보여준다. FP4 input 지원이 모든 operator의 FP4 output까지 지원한다는 말은 아니다.

### 6.1 FP32/FP64 fixed-point emulation 및 Ozaki 계열
ROCm develop precision documentation [5a]는 hipBLASLt의 fixed-point emulation과 Ozaki II 계열, precision target 및 fallback 조건을 설명한다. 개념적으로 입력을 여러 정수 성분/모듈러 표현으로 분해하여 integer GEMM 등의 높은 처리량을 활용하고 결과를 재구성한다. 이는 hardware native FP64 peak가 높아졌다는 뜻이 아니다. workspace, input range, shape, epilogue, Inf/NaN 및 IEEE/bitwise equivalence 제한이 존재한다. 실제 설치 버전의 기능 지원과 numerical accuracy를 확인해야 한다.
HPC에서 residual/convergence, cancellation, ill-conditioning, mixed magnitude 및 special values를 별도 평가한다. 제조사의 accuracy test와 고객 workload의 허용 오차는 다를 수 있다.

## 7. 2026년 12월 3일 ZenDNN 6.1: CPU AI의 실제 기술 변화
AMD의 공식 기술 기사 [7], ZenDNN 6.1 user guide 57300(2026-11-04) [8][9], AOCL-DLP 소개 [10]를 연결한다. 6.0의 FP16 기능 지원에 이어 6.1은 Venice EPYC에서 performance-qualified FP16 inference를 강조했다. DA8W4, dense/MoE, speculative decoding 및 vLLM v0.31.0까지의 호환성을 12/3 기사에서 소개한다. version/feature combinations는 실제 release support matrix를 확인한다.

~~~mermaid
flowchart TD
 A["vLLM / PyTorch / supported framework"] --> Z["zentorch / ZenDNN graph integration"]
 Z --> O["Pattern matching / fusion / dispatch"]
 O --> G["AOCL-DLP GEMM and specialized primitives"]
 O --> F["Framework native fallback when unsupported"]
 G --> C["EPYC Zen vector execution / cache / NUMA"]
 F --> C
 C --> R["Inference output + SLO / quality"]
~~~

| 6.1 공개 기능 | 의미 | 검증 |
|---|---|---|
| FP16 performance qualification | 지원 Venice path의 성능 평가 확대 | equal model and quality, dtype path |
| DA8W4 | dynamic 8-bit activation / 4-bit weight | scale, packing, dequantization, accuracy |
| MoE fused operators | expert routing 및 grouped matmul 등 비용 절감 | routing skew, active experts, tail |
| vLLM plugin | supported serving integration | exact release, actual dispatch/fallback |
| speculative decoding | accepted output token의 효율 향상 가능 | acceptance, TTFT/TPOT, distribution |
| RAG/audio | CPU inference 활용 범위 | embedding quality, audio metric |

AMD AOCL-DLP 기사 [10]가 정리한 제조사 결과는 vLLM+ZenDNN의 FP16 output throughput 최대 1.73×(6th Gen EPYC, vLLM baseline), 5th Gen의 Mixtral-8x7B DA8W4 vs BF16 최대 2.54× 등의 사례다. 서로 다른 비교 조건이며 CPU 간 직접 비교나 모든 모델의 개선율이 아니다. 정확한 model/processor/benchmark 조건은 원문 footnote를 따른다. 이 문서에서는 해당 benchmark를 재실행하지 않았다.

### 7.1 CPU inference에서 왜 packing과 microkernel이 중요한가
CPU SIMD/vector execution은 contiguous data, suitable layout, instruction throughput 및 cache reuse를 활용한다. GEMM을 작은 tile의 microkernel로 나누면 register에 partial sums를 유지하고 A/B panel의 재사용을 높일 수 있다. weight packing은 반복 inference에서 비용을 상쇄할 수 있지만 startup time과 memory footprint를 증가시킨다. AVX-512 FP16 및 VNNI/INT8 지원은 제품별 CPUID/OS 지원 및 실제 library dispatch를 확인해야 한다.
NUMA domain마다 weight replication 여부, thread affinity, request batching, cache footprint가 다르다. 모든 core를 사용하면 항상 throughput이 늘지는 않는다. memory bandwidth, oversubscription, per-thread latency를 함께 확인한다.

### 7.2 MoE와 data movement
Mixture of Experts는 routing으로 일부 experts만 token에 활성화한다. 총 parameter 수와 active parameter 수는 다르며, expert weights의 residency/placement는 전체 memory footprint에 영향을 준다. 예시 8 experts 중 2개 선택이면 expert computation의 일부를 줄일 수 있지만 shared layers, gating, routing, imbalance 및 dispatch overhead가 남는다.
| 위험 | 관측 |
|---|---|
| expert load imbalance | tokens per expert, max/mean |
| small expert GEMM | launch/packing overhead, tile utilization |
| remote memory | NUMA traffic, cache miss |
| sparse batching | token arrival 및 expert batch size |
| quantization degradation | per-layer/expert errors, task metric |

### 7.3 CPU / GPU / NPU 선택
| workload | 검토 엔진 | 결정 기준 |
|---|---|---|
| retrieval/embedding, small model | CPU, NPU 또는 GPU | model support, batch, latency |
| 큰 dense training | GPU 중심 | matrix, HBM, collective |
| low-batch inference | CPU/GPU | weight residency, TTFT/TPOT |
| local always-on inference | NPU/CPU/GPU | power, fallback, graph support |
| orchestration and pre/post | CPU | branch, I/O, NUMA |

모든 경우 정답은 제품과 workload에 따라 달라진다. system goodput와 energy/request를 비교한다.

## 8. Speculative decoding의 단순 성능 모델
Draft model이 K tokens의 후보를 만들고 target이 검증하는 접근이다. sampling distribution의 보존 여부는 algorithm/implementation 조건이 있다. speedup만으로 정확성을 판단하지 않는다.
가상 모델 baseline target token 10 ms, draft 후보 4개 생성 총 4 ms, target verification 15 ms, 한 round에서 평균 3 valid output tokens라면 19/3≈6.33 ms/token, speedup≈1.58×. candidate acceptance, correction token, scheduler overhead, batch에 따라 달라진다. 실제 ZenDNN/ROCm 결과가 아니다.

## 9. Validation plan: accuracy before throughput
| ID | 시험 | evidence |
|---|---|---|
| NUM-01 | dtype conversion on finite/edge/special inputs | expected encoding/rounding |
| NUM-02 | FP8 variant compatibility | metadata, explicit numeric conversion |
| NUM-03 | MX block scale | error vs distribution, saturation, zero |
| NUM-04 | matrix shape/layout | independent reference |
| NUM-05 | accumulation | tolerance, integer range, NaN/Inf |
| NUM-06 | mixed-precision model | held-out quality and regression |
| NUM-07 | runtime/libraries | actual selected kernel/fallback |
| NUM-08 | CPU thread/NUMA | measured throughput and p99 |
| NUM-09 | MoE skew/spec decode | correctness, accepted output, latency |
| NUM-10 | end-to-end | SLO, energy, model hash, exact workload |

[Python 교육 모델](amd_platform_models.py)은 MXFP4 ideal packing, fixed-scale E2M1 nearest rounding, simple dot product error, BF16 round-to-nearest-even finite examples 및 speculative decoding 산술을 확인한다. 실제 AMD instruction, compiler 또는 device benchmark가 아니다.

## 원문
1. [AMD ROCm Matrix Core Programming on CDNA3/4](https://rocm.blogs.amd.com/software-tools-optimization/matrix-cores-cdna/README.html)
2. [HIP 6.2.4 FP8 definitions](https://rocm.docs.amd.com/projects/HIP/en/docs-6.2.4/reference/fp8_numbers.html)
3. [AMD ROCm MXFP4/MXFP6 quantization](https://rocm.blogs.amd.com/software-tools-optimization/mxfp4-mxfp6-quantization/README.html)
4. [hipBLASLt 10.2.0 overview](https://rocm.docs.amd.com/projects/hipBLASLt/en/docs-10.2.0/what-is-hipBLASLt.html)
5. [ROCm 10.2.0 precision support](https://rocm.docs.amd.com/en/docs-10.2.0/reference/precision-support.html)
5a. [ROCm develop precision support and fixed-point emulation](https://rocm.docs.amd.com/en/develop/reference/precision-support.html)
6. [hipBLASLt develop overview](https://rocmdocs.amd.com/projects/hipBLASLt/en/develop/what-is-hipBLASLt.html)
7. [AMD ZenDNN 6.1 article — 2026-12-03](https://www.amd.com/en/developer/resources/technical-articles/2026/performance-qualified-fp16-inference-and-expanded-quantization-o.html)
8. [AMD ZenDNN 6.1 user guide 57300](https://docs.amd.com/r/en-US/57300-ZenDNN-user-guide/ZenDNN?contentId=DaZDz7ZT3gKcwMjyaOBR2A)
9. [ZenDNN public developer hub](https://www.amd.com/en/developer/zendnn.html)
10. [AMD Meet AOCL-DLP](https://www.amd.com/en/developer/resources/technical-articles/2026/meet-aocl-dlp.html)

**결론:** low precision은 hardware peak, weight representation, memory traffic, algorithm accuracy의 결합 문제다. CPU ZenDNN과 GPU ROCm의 성능 경쟁은 같은 workload/quality/latency에서 비교해야 한다. 정밀도가 달라진 결과의 correctness와 운영상의 regression을 먼저 확인한다.
