# 51. NVIDIA MathDx — GPU 커널 내부 수치 연산과 융합 설계

기준일 2026-12-29. [전체 NVIDIA 기술 목차](README.md). 공개 MathDx 및 cuFFTDx/cuSolverDx/cuRANDDx 문서에 근거한 독립 엔지니어링 리뷰. 기존 cuBLAS/cuFFT 보고서와 달리 **device-side composition**을 분석한다. NVIDIA GPU/MathDx SDK 실행은 NOT_RUN. 자체 JavaScript 수치 참조 실험은 실행했다.

## 1. Host library 호출과 device extension의 차이

GPU에서 계산할 때 전통적으로 host가 라이브러리 API를 호출하여 여러 kernel을 제출한다. MathDx는 일부 지원 연산을 사용자 CUDA kernel 안에 구성하여 intermediate global-memory traffic과 kernel boundary를 줄이는 접근이다 [1].

| 구성 | 주요 목적 | 검증해야 하는 계약 |
|---|---|---|
| cuBLASDx | device-side GEMM 등 | shape/layout, input/accumulation dtype |
| cuFFTDx | kernel 내부 FFT | size/type/direction, normalization |
| cuSolverDx | 지원 factorization/solve 등 | conditioning, residual, status |
| cuRANDDx | kernel 내부 난수 생성 | generator/seed/sequence, distribution |
| nvCOMPDx | device-side 압축 관련 연산 | format, buffer and byte correctness |

개별 library가 모든 기존 host API를 대체하는 것은 아니다. MathDx 공개 installation guide는 서로 다른 device extensions를 함께 사용하면 같은 MathDx release를 사용하는 조건을 명시한다 [2]. SDK version, supported architecture, CUDA toolkit와 compiler compatibility를 반드시 기록한다.

~~~mermaid
flowchart LR
    A[Input in global memory] --> B[Load local tile]
    B --> C[Preprocess]
    C --> D[Device-side numerical operation]
    D --> E[Postprocess]
    E --> F[Store final result]
    G[Registers / shared memory] -.-> C
    G -.-> D
    G -.-> E
~~~

## 2. Fusion의 실제 경제성

가상 signal batch의 intermediate complex64 array 크기가 64 MiB이고 두 kernel 사이에서 한 번 write, 한 번 read가 발생한다고 가정한다.

| 경로 | intermediate traffic |
|---|---:|
| separate kernels | 128 MiB |
| 완전한 local fusion 가정 | 0 B |

1 TB/s의 effective global bandwidth를 가정하면 추가 traffic의 단순 시간 하한은 0.134218 ms다. 실제 saving은 cache hits, pipeline overlap, load/store instruction, register spills, occupancy, memory arbitration 및 kernel launch에 의존한다. Fusion이 register pressure를 높여 occupancy를 낮출 수 있으므로 latency가 반드시 개선되는 것은 아니다.

### Resource review

- Registers: thread당 register 수와 allocation granularity.
- Shared memory: FFT workspace, input/output tile와 staging buffer.
- Threads/FFT: transform 하나를 처리하는 execution group.
- FFTs/block: 한 block에서 동시에 처리하는 transform 수.
- Kernel launch: descriptor에서 요구한 block dimension, dynamic shared memory.
- Workspace: 특정 algorithm의 외부 memory requirement와 lifetime.
- Tail: batch size가 block당 transform 수로 나누어지지 않는 경우.

cuFFTDx의 공개 설명은 block-level FFT에 register/shared memory가 사용될 수 있고 descriptor로 resource requirement를 얻는 방법을 제공한다 [3]. 실제 resource count는 selected FFT description에 따라 다르다.

## 3. FFT reference와 normalization

DFT는 X[k]=sum(x[n]exp(-j2πkn/N)), inverse는 x[n]=(1/N)sum(X[k]exp(j2πkn/N))로 정의했다. 라이브러리 자체의 inverse normalization은 documentation 계약을 확인해야 한다. 직접 DFT는 O(N²)이고 radix-based FFT는 대표적으로 O(N log N)이다. DFT reference가 고속 FFT 구현이라는 뜻은 아니다.

[독립 실행 코드](numerics_reference_lab.mjs)의 4-point DFT:
| k | real | imaginary |
|---:|---:|---:|
| 0 | 10 | 0 |
| 1 | -2 | 2 |
| 2 | -2 | 0 |
| 3 | -2 | -2 |

입력 [1,2,3,4]. Impulse의 spectrum이 모두 1이고 inverse round-trip이 허용오차 1e-9 이내이며 DC가 10임을 확인했다. 실제 cuFFTDx 출력과 대조하지 않았다.

## 4. 수치 연산의 결합 사례

### Spectral filtering

~~~mermaid
flowchart LR
    A[Input signal] --> B[Window / scaling]
    B --> C[FFT]
    C --> D[Frequency-domain multiplication]
    D --> E[Inverse FFT]
    E --> F[Normalize and write]
~~~

Linear convolution을 FFT로 구현할 때 input length N, filter length M이면 alias-free result에 필요한 transform length는 최소 N+M−1이다. Circular convolution을 의도하는 경우와 구분한다. Real/complex layout, Hermitian symmetry와 Nyquist bin 처리도 확인한다.

### Batched small linear systems

여러 independent small matrix를 처리할 때 host API submission 또는 global memory intermediate를 줄일 가능성이 있다. 그러나 LU factorization의 pivoting과 Cholesky의 SPD 조건, QR의 numerical stability를 무시하면 빠른 잘못된 계산이 된다.

| 알고리즘 | input 조건 | 독립 판정 |
|---|---|---|
| Cholesky | Hermitian/symmetric positive definite | norm(A−LL^T) |
| LU | factorization/pivoting contract | norm(PA−LU) |
| QR | shape and rank conditions | norm(A−QR), orthogonality |
| linear solve | nonsingular or supported contract | relative residual, forward error |

cuSolverDx가 지원하는 batched factorization과 solve 범위는 release 문서에서 확인한다 [4].

### 난수 생성과 Monte Carlo

cuRANDDx는 GPU kernel 내부 RNG를 제공한다 [5]. 실제 시험은 generator, seed, subsequence, offset, distribution 및 per-thread mapping을 고정한다. 동일 seed라도 generator 또는 mapping이 바뀌면 같은 sequence를 기대하지 않는다. Uniform distribution의 sample mean만으로 independence와 tail behavior를 입증하지 않는다. 암호학적 난수로의 사용 가능성은 별도 보안 계약이며 일반 scientific RNG를 자동으로 암호학적 안전으로 해석하지 않는다.

## 5. 성능 실험 설계

| 비교 | 고정 조건 | 기록 |
|---|---|---|
| host API vs fused | 동일 input, precision, math | result difference |
| cold vs warm | same artifact | setup/compile time |
| FFT sizes | same signal convention | throughput, memory |
| block shape | exact descriptor | occupancy and resources |
| batch tail | odd counts | output completeness |
| mixed workload | isolated approved GPU | latency distribution |

성능 수치는 FFT/s, sample/s, system wall time 및 useful result/s의 분모를 명확히 구분한다.

## 6. Qualification matrix

| ID | 시험 | 요구 evidence |
|---|---|---|
| DX01 | package identity | same MathDx release and compatible toolkit |
| DX02 | capability | selected SM and descriptor |
| DX03 | FFT impulse | exact mathematical reference |
| DX04 | FFT round-trip | normalization and tolerance |
| DX05 | tail | every batch item processed once |
| DX06 | layout | strides, buffer shape |
| DX07 | solver | residual and conditioning |
| DX08 | RNG | generator mapping, distributions |
| DX09 | resource | registers/shared/workspace |
| DX10 | fusion | reference equivalence |
| DX11 | performance | actual end-to-end time |
| DX12 | regression | compiler/driver/architecture matrix |

## 7. 리더의 판단

MathDx의 설계 가치는 계산 자체의 속도뿐 아니라 수치 연산을 데이터 경로 안에 배치하는 것이다. 공개 API를 검토하되 hardware performance, resource allocation, kernel boundary 및 correctness evidence를 동일한 실험 조건으로 확인한 뒤 제품화 여부를 결정한다. 이번에는 JavaScript DFT reference만 실행했다.

## 출처
- [1] [NVIDIA MathDx](https://docs.nvidia.com/cuda/mathdx/index.html)
- [2] [cuFFTDx installation and MathDx compatibility](https://docs.nvidia.com/cuda/cufftdx/installation.html)
- [3] [First FFT using cuFFTDx](https://docs.nvidia.com/cuda/cufftdx/introduction1.html)
- [4] [cuSolverDx documentation](https://docs.nvidia.com/cuda/cusolverdx/)
- [5] [cuRANDDx documentation](https://docs.nvidia.com/cuda/curanddx/)
