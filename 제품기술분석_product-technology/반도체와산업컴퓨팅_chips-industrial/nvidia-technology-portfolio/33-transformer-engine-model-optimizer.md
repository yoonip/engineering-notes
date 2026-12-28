# 33. Transformer Engine·Model Optimizer — FP8 학습, 스케일링 및 양자화 품질 검증

기준일 2026-12-28. 공개 Transformer Engine 및 Model Optimizer 문서를 검토했다. 검색 시 개발 문서가 표시되는 경우 stable release API로 단정하지 않는다. 실제 학습·FP8 casting·ModelOpt 실행은 NOT_RUN. [목차](README.md).

## 1. FP8 format과 scaling의 분리

FP8는 하나의 format이 아니다. 공개 Transformer Engine guide [1]는 E4M3(최대 유한 절댓값 448)와 E5M2(최대 유한 절댓값 57,344)의 tradeoff를 설명한다. E4M3는 더 많은 fraction precision을, E5M2는 더 넓은 exponent range를 제공한다.

| 형식 | exponent bits | fraction bits | 최대 유한 절댓값 |
|---|---:|---:|---:|
| E4M3 (TE 설명의 format) | 4 | 3 | 448 |
| E5M2 | 5 | 2 | 57,344 |
| BF16 | 8 | 7 | 약 3.39e38 |
| FP16 | 5 | 10 | 65,504 |

모든 8-bit format의 NaN/Inf/subnormal 및 saturation behavior가 동일하지 않다. Quantization 시 scaling multiplier a=Fmax/amax, 저장값 q≈Q(x×a), reconstruction x_hat≈q/a. a와 inverse scale를 혼용하지 않는다.

## 2. Current vs Delayed vs Block scaling

~~~mermaid
flowchart TD
    X[Tensor] --> A[Compute current amax]
    X --> B[Historical amax]
    X --> C[Local blocks]
    A --> Q[Cast into low precision]
    B --> Q
    C --> Q
    Q --> M[Low-precision GEMM / operation]
    M --> R[Scale-aware result]
~~~

| Recipe | scale granularity | 주요 tradeoff |
|---|---|---|
| Current | current per-tensor amax | extra read/reduction, current range |
| Delayed | historical amax | fewer tensor reads, sudden changes |
| FP8 blockwise | local FP32 scale | fine granularity, metadata/layout |
| MXFP8 | 32 elements / E8M0 scale in documented recipe | hardware support and packing |

개발 문서 [2,3]의 동작을 참고하되 정확한 support 및 kernel shape는 사용 release를 확인한다.

### 실제 CPU 실험: scale range

values=[1,4,16], E4M3 nominal Fmax=448.
- Delayed reference amax=4 → scaled=[112,448,1792], 한 값이 finite nominal range 밖.
- Current amax=16 → scaled=[28,112,448], range 밖 0개.
[실행 코드](accelerator_models.py)에서 out-of-range count 1 대 0을 확인했다.

이 실험은 bit-exact FP8 cast가 아니다. Out-of-range 값이 실제 hardware에서 saturation, Inf 또는 다른 결과로 처리되는지는 operation/format contract에 의존한다. 실제 TE delayed recipe의 margin/history algorithm도 단순화했다.

## 3. Quantization의 데이터 이동 비용

1 billion values를 BF16으로 저장하면 raw 2 GB, FP8은 1 GB. MXFP8식 32-element block당 one-byte scale 가정 시 1 GB+31.25 MB=1.03125 GB. Alignment, metadata, additional layouts, duplicated transpose 및 workspace 제외. 1.94× raw storage ratio이며 실측 memory reduction은 아니다.

Current scale은 amax reduction과 cast를 위한 데이터 읽기가 필요하다. Delayed scale은 history로 scale을 결정하므로 해당 reduction을 현재 cast의 critical path 밖으로 옮길 수 있다 [2]. 실제 memory transactions와 overlap 및 distributed amax synchronization을 측정해야 한다.

## 4. Model Optimizer: PTQ, QAT, QAD

| 방법 | 원리 | 검증 |
|---|---|---|
| PTQ | pre-trained weights의 calibration/quantization | representative data, layer sensitivity |
| QAT | simulated quantization을 포함한 fine-tuning | training loss and final export |
| QAD | teacher output을 활용한 accuracy recovery | teacher/student separation and quality |
| Distillation | teacher 지식을 student에 전달 | task metrics, capacity and compute |
| Pruning | parameter/structure 일부 감소 | supported sparse kernels, accuracy |

Model Optimizer 공개 문서 [4,5]는 quantization과 distillation 및 QAT/QAD workflows를 설명한다. 특정 recipe의 vendor benchmark는 모델, calibration dataset, backend, metric과 version이 지정된 범위에서 해석한다. Quantization은 항상 speedup을 만들지 않는다. Cast/scale overhead, unsupported kernels와 runtime fallback이 비용을 발생시킬 수 있다.

~~~mermaid
flowchart LR
    A[Original BF16 checkpoint] --> B[Calibration / PTQ]
    B --> C[Quantized checkpoint]
    C --> D[Optional QAT or QAD]
    D --> E[Export]
    C --> E
    E --> F[Runtime and quality verification]
~~~

## 5. 정확도와 성능의 검증 기준

| layer | metric |
|---|---|
| scale | amax history, clipping/out-of-range, zero fraction |
| tensor | absolute/relative error, cosine, extreme outliers |
| operator | output reference and accumulation |
| training | loss, gradients, convergence and instability |
| model | accuracy, perplexity, task metrics |
| inference | TTFT/TPOT, throughput, memory, energy |
| export | graph/format/layout and compatibility |

평균 tensor MSE만 낮다고 model output quality가 보존되는 것은 아니다. Top-k token ordering, MoE routing, long-context 및 rare input의 민감도를 확인한다. QAT/QAD의 train split과 final test split은 구분한다.

## 6. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| QF01 | dtype contract | supported formats and rounding |
| QF02 | scale reference | amax and scaling convention |
| QF03 | extrema | zero, small, large finite values |
| QF04 | blocks | partial block and transpose/layout |
| QF05 | GEMM | high-precision reference |
| QF06 | history | current vs delayed distribution changes |
| QF07 | distributed | amax/group semantics |
| QF08 | PTQ/QAT/QAD | dataset/teacher/recipe manifest |
| QF09 | export | checkpoint and runtime equivalence |
| QF10 | release | matched quality and measured speed |

이번에 실행한 것은 range 계산과 일반 수치 참조만이다. 실제 TE/ModelOpt package install, GPU training, model download 및 production export는 수행하지 않았다.

## 출처
- [1] [TE FP8 Current Scaling](https://nvidia.github.io/TransformerEngine/features/low_precision_training/fp8_current_scaling/fp8_current_scaling.html)
- [2] [TE FP8 Delayed Scaling](https://nvidia.github.io/TransformerEngine/features/low_precision_training/fp8_delayed_scaling/fp8_delayed_scaling.html)
- [3] [TE MXFP8](https://nvidia.github.io/TransformerEngine/features/low_precision_training/mxfp8/mxfp8.html)
- [4] [Model Optimizer overview](https://nvidia.github.io/Model-Optimizer/getting_started/1_overview.html)
- [5] [Model Optimizer QAT/QAD](https://nvidia.github.io/Model-Optimizer/guides/quantization_aware_training_and_distillation.html)
