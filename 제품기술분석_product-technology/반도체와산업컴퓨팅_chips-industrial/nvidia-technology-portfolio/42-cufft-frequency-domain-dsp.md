# 42. cuFFT·cuFFTDx·cuFFTMp — 주파수 변환, GPU 신호처리와 수치 검증

기준일 2026-12-29. NVIDIA cuFFT 13.5 공개 API와 수학 원리 기반 독립 리뷰. 실제 GPU FFT 및 distributed FFT는 NOT_RUN. 작은 직접 DFT 계산만 CPU에서 실행했다. [목차](README.md).

## 1. 왜 FFT가 필요한가

Discrete Fourier Transform은 N개의 시간/공간 sample을 N개의 주파수 성분으로 표현한다.
Forward: X[k]=Σ x[n] exp(−j2πkn/N).
Inverse: x[n]=(1/N)Σ X[k] exp(+j2πkn/N).
직접 DFT는 O(N²) complex arithmetic, FFT는 효율적인 분해로 O(N log N) 규모로 계산한다. cuFFT는 GPU transform library이며 cuFFTW는 FFTW와의 porting interface를 제공한다 [1].

| library | execution boundary |
|---|---|
| cuFFT | host API launches GPU FFT |
| cuFFTW | FFTW-compatible interface |
| cuFFTDx | device-side FFT integration |
| cuFFTMp | distributed/multi-process FFT workflow |

각 library의 지원되는 sizes, precisions, layouts 및 toolchain compatibility는 해당 release 문서로 확인한다.

## 2. C2C·R2C·C2R

~~~mermaid
flowchart LR
    R[Real samples] --> F[R2C transform]
    F --> H[Half-spectrum and Hermitian symmetry]
    H --> I[C2R inverse]
    I --> N[Normalize if required]
    N --> O[Reconstructed real samples]
    C[Complex samples] --> D[C2C transform]
~~~

실수 input의 spectrum은 X[N−k]=conjugate(X[k])라는 Hermitian symmetry를 갖는다. 따라서 1D R2C에서는 floor(N/2)+1개의 complex bins만 표현할 수 있다. In-place R2C layout에는 추가 padding이 필요할 수 있으므로 실제 API와 strides를 확인한다.

| N | FP32 real input | complex64 full | R2C half spectrum |
|---:|---:|---:|---:|
| 1024 | 4096 B | 8192 B | 4104 B |
| 1025 | 4100 B | 8200 B | 4104 B |

Metadata, alignment 및 workspace는 제외한 raw payload다.

## 3. Normalization과 실제 독립 계산

Forward와 inverse 모두에 1/N을 넣지 않는 transform convention에서는 inverse(forward(x))=N x가 된다. 따라서 inverse 후 normalization을 어디서 수행하는지 명시한다. API별 scaling 계약을 확인하지 않으면 결과가 정확한 waveform 형태를 갖고도 amplitude가 N배 틀릴 수 있다.

[CPU reference](numerical_reference.py)에서 x=[1,2,3,4,5]의 직접 DFT와 unscaled inverse를 계산하고 5로 나눈 뒤 비교했다.
최대 복소수 절대 오차: **1.137e−15**.
이는 Python double-precision complex 계산 결과이고 cuFFT 또는 GPU 성능 측정이 아니다.

DC test: x[n]=1, N=8이면 X[0]=8, 나머지는 이론적으로 0. Test suite는 DC magnitude와 round-trip을 검증했다.

## 4. Sampling, frequency resolution, aliasing

Fs=48 kHz, N=4096의 가상 block:
- observation time N/Fs = 85.333 ms.
- bin spacing Fs/N = 11.71875 Hz.
- Nyquist frequency = 24 kHz.

Zero padding은 더 촘촘한 frequency grid를 만들 수 있지만 실제 관측 시간에 의해 제한된 두 신호 분리능을 자동으로 개선하지 않는다. Frequency가 정확히 bin center에 없을 때 spectral leakage가 생기며 window function은 leakage와 amplitude/width tradeoff를 바꾼다.

| 시험 | 예상 |
|---|---|
| impulse | flat ideal magnitude |
| constant signal | DC |
| bin-centered tone | known frequency bins |
| off-bin tone | leakage pattern |
| real input | Hermitian symmetry |
| forward/inverse | normalized reconstruction |

## 5. Convolution과 FFT

Linear convolution of lengths M,N has M+N−1 outputs. DFT multiplication은 circular convolution을 계산하므로 linear convolution을 얻으려면 충분한 zero padding이 필요하다.

~~~mermaid
flowchart LR
    A[Input] --> P[Pad to supported FFT size]
    B[Filter] --> Q[Pad filter]
    P --> F[FFT]
    Q --> G[FFT]
    F --> M[Pointwise multiply]
    G --> M
    M --> I[Inverse FFT]
    I --> S[Scale and select valid output]
~~~

가상 N=4096, filter length=129 → linear output length 4224. 4096-point circular transform을 그대로 적용하면 tail이 앞쪽으로 wrap될 수 있다. 실제 transform size 선정은 padding overhead와 factorization efficiency를 비교한다.

## 6. Plan, workspace, batched transforms

cuFFT 문서는 여러 precision, transform types, multi-dimensional/strided/batched operation과 여러 GPU를 지원하는 기능을 설명한다 [1]. CUDA 13.0부터 minimum supported architecture는 SM75로 명시한다. 과거 Volta용 toolkit 지원 정보와 현재 version을 혼합하지 않는다.

| 단계 | 검토 |
|---|---|
| plan creation | size/rank, dtype, layout |
| workspace | queried allocation |
| input | shape, embedding and strides |
| batch | independent buffers / distances |
| execution | CUDA stream and completion |
| reuse | compatible transform shape and plan |

FFT size별 performance는 factorization, memory locality, temporary data 및 architecture에 좌우된다. setup와 first execution의 JIT 비용을 steady-state에서 분리한다.

## 7. Distributed transform의 병목

3D FFT는 한 axis를 변환한 뒤 다음 axis가 local하도록 data redistribution을 요구할 수 있다. Distributed FFT에서는 all-to-all communication, topology, partition balance 및 buffer memory가 compute보다 더 큰 비용이 될 수 있다. Strong/weak scaling 및 communication overlap을 별도 측정한다. cuFFTMp가 모든 size와 decomposition에서 동일 성능을 제공한다고 단정하지 않는다.

## 8. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| FT01 | type | C2C/R2C/C2R contract |
| FT02 | size | odd/even and supported constraints |
| FT03 | DC/impulse | exact theoretical reference |
| FT04 | tones | peak location and leakage |
| FT05 | inverse | normalization and tolerance |
| FT06 | real symmetry | conjugate bins |
| FT07 | layout | strides/padding/batch distance |
| FT08 | convolution | independent direct convolution |
| FT09 | plan | version/device and workspace |
| FT10 | timing | setup vs steady state |
| FT11 | distributed | global result and communication |
| FT12 | release | accuracy and measured resource envelope |

## 원문
- [1] [cuFFT API reference, CUDA 13.5](https://docs.nvidia.com/cuda/cufft/index.html)
