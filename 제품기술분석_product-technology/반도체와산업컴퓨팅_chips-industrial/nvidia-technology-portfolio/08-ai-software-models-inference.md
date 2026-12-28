# 08. CUDA-X·TensorRT·NeMo·NIM·Nemotron: 모델에서 제품까지

기준일 2026-12-28. 기존 Rubin 리뷰의 server performance와 구별하여 software lifecycle, model deployment 및 numerical/behavioral verification을 분석한다. 실제 GPU inference와 checkpoint 실행은 NOT_RUN이다. [목차](README.md).

## 1. 발표와 가용성

| 날짜 | 기술 | 확인한 상태 |
|---|---|---|
| 2026-12-01 | Nemotron 4 Super | 업체 발표; 첫 Nemotron 4 모델은 2027년 초 예상 [A1] |
| 2026-12-01 | Nemotron 3.5 Decision | mid-December release 계획 [A1] |
| 2026-12-15 | Nemotron 3.5 Decision 8B BF16 | 공식 model card에 Hugging Face/API Catalog 공개일 기재 [A2] |
| 확인일 | NVFP4 Decision checkpoint | 공개 model card 확인 [A3] |
| 확인일 | TensorRT / TensorRT-RTX | dynamic shapes 및 optimization profile 공식 문서 [A4,A5] |
| 확인일 | TensorRT LLM / NIM / NeMo | 공개 SDK 및 deployment 경로 [A6–A9] |

Nemotron 4 Super가 이미 일반 다운로드 가능하다고 쓰지 않는다. 업체의 최대 token generation improvement는 향후 제품 및 특정 benchmark 조건으로 해석한다.

## 2. Software architecture: 서로 다른 추상화 계층

~~~mermaid
flowchart TD
    A[Dataset and foundation checkpoint] --> B[NeMo training / post-training]
    B --> C[Export and model compatibility]
    C --> D[TensorRT / TensorRT LLM runtime]
    D --> E[NIM or inference service]
    E --> F[Application / agent orchestration]
    D --> G[CUDA / cuBLAS / cuDNN / NCCL]
    G --> H[GPU and system hardware]
    I[Evaluation, telemetry, policy] -.-> B
    I -.-> D
    I -.-> F
~~~

| 층 | 기능 | 검증 경계 |
|---|---|---|
| CUDA | GPU programming runtime/toolchain | memory, stream, numerical correctness |
| CUDA-X libraries | domain acceleration | supported API/dtype and reference |
| cuBLAS/cuDNN | linear algebra/deep learning primitives | shapes/precision/layout |
| NCCL | collective communication | rank topology and data integrity |
| TensorRT | neural network inference optimization | graph/engine/profile |
| TensorRT LLM | LLM runtime optimization | paged KV, batching, parallelism |
| NeMo | training/post-training/export | dataset, checkpoint, training recipe |
| NIM | containerized inference deployment | model/runtime support, API and version |
| Dynamo | distributed serving coordination | routing and end-to-end goodput |
| Nemotron | model family | task accuracy, calibration, license |

NIM을 사용한다고 모든 model과 GPU에서 같은 backend가 선택된다는 뜻은 아니다. 모델별 NIM support matrix, container tag, runtime version 및 license를 확인한다. NeMo Export-Deploy는 TensorRT 및 vLLM 등을 통한 배포 경로도 제공한다 [A8].

## 3. TensorRT builder와 runtime

TensorRT는 network graph의 operators 및 tensor formats를 바탕으로 GPU에 맞는 tactic/kernel을 선택하고 optimized engine을 구성한다. 실제 builder와 runtime의 API·engine compatibility는 제품 및 version-dependent다.

~~~mermaid
flowchart LR
    A[Model / supported ONNX graph] --> B[Parser / network definition]
    B --> C[Builder config and precision]
    C --> D[Optimization profiles and tactics]
    D --> E[Serialized engine]
    E --> F[Runtime context]
    G[Input tensors] --> F
    F --> H[Output tensors]
~~~

Shape layout, strides, alignment, plugin support, memory requirements, calibration/precision mode, dynamic output shape, kernel launch와 synchronization을 확인한다. Build 시간에 최적화된 engine을 다른 GPU/driver 버전에 그대로 사용할 수 있는지 공식 compatibility 조건을 확인한다.

### Dynamic shape profile

공식 guide [A4]는 min/opt/max 범위를 지정하여 optimization profile을 만든다. 예시 image input NCHW:
| profile | min | opt | max |
|---|---|---|---|
| P0 | 1×3×224×224 | 4×3×224×224 | 8×3×224×224 |
| P1 | 1×3×512×512 | 2×3×512×512 | 4×3×512×512 |

이는 설계 예시다. max shape가 supported라도 optimal throughput을 보장하지 않는다. shape 범위가 넓으면 일부 tactic이 제한되거나 memory usage가 커질 수 있다. P0에서 batch=9나 해상도=512 입력은 명시된 범위 밖이다. application은 supported profile인지 검증하고 명확한 error를 처리해야 한다.

### 실무 benchmark scaffold

TensorRT 설치 및 모델 준비 후 본인 소유/승인된 GPU에서 공식 trtexec의 버전별 옵션을 확인한다. 아래는 일반적인 흐름이며 이 문서에서 실행하지 않았다.

~~~bash
trtexec --help
# model.onnx는 직접 생성 또는 사용권을 가진 테스트 모델이어야 한다.
# 실제 binding 이름과 shape는 model graph에서 확인한다.
trtexec --onnx=model.onnx --saveEngine=model.engine
trtexec --loadEngine=model.engine
~~~

Timing cache, engine portability, warm-up, CPU transfer time, throughput, data correctness를 별도 확인한다. trtexec throughput만으로 서비스 응답 시간이 증명되지 않는다. 동일 모델의 reference CPU/PyTorch 출력과 비교해야 한다.

## 4. TensorRT LLM의 주요 최적화

| 기능 | 의도 | 검증 질문 |
|---|---|---|
| in-flight batching | 요청을 동적으로 묶기 | throughput vs TTFT/p99 |
| paged KV cache | variable sequence memory 관리 | fragmentation, eviction, reuse |
| quantization | reduced compute/memory | quality and numerical tolerance |
| speculative decoding | draft proposal을 검증해 token generation 가속 | acceptance rate, correctness |
| tensor parallelism | layer tensor 분산 | collective overhead |
| pipeline parallelism | layer stage 분산 | pipeline bubbles |
| expert parallelism | MoE experts 분산 | routing and all-to-all imbalance |

가상 speculative decoder: target-only 토큰당 10 ms. draft+verification 한 cycle 25 ms로 평균 accepted output 4 tokens이면 6.25 ms/token의 단순 모델(1.6x). accepted 2 tokens면 12.5 ms/token으로 느려진다. 실제 algorithm의 exactness, verification, sampling과 overhead는 다르다.

LLM workload는 동일한 model checkpoint, tokenizer, prompt, generation settings, sampling seeds 및 output quality 조건을 유지한다. 정답이 여러 개인 text generation에서는 exact string 일치만으로 정확도를 판단하기 어렵다. deterministic operator test와 application-level eval을 분리한다.

## 5. Nemotron 3.5 Decision 8B의 설계 의미

공식 12월 15일 BF16 model card [A2]는 8.49B parameter, dense Transformer with bidirectional attention, one forward pass per read, Ampere 이상 GPU(충분한 memory 필요)를 설명한다. 약 17 GB BF16 weights plus overhead를 명시한다. 계산상 8.49e9×2 =16.98 GB. 별도의 NVFP4 checkpoint [A3]는 mixed precision export이며 4-bit raw weight size만으로 실제 memory requirement를 추정할 수 없다.

Decision model은 evidence로부터 choice/probability/score를 제공하여 더 큰 모델의 호출 여부, 문서 분류, 사람에게 escalation을 결정하는 workflow에 사용될 수 있다. 일반 생성형 모델과 목적이 다르며 dedicated safety model이나 deterministic authorization policy를 대체하지 않는다.

~~~mermaid
flowchart TD
    A[Task and supplied evidence] --> B[Decision model]
    B --> C[Calibrated confidence / score]
    C --> D[Application rules and thresholds]
    D --> E[Complete low-risk classification]
    D --> F[Escalate to larger model]
    D --> G[Human review when required]
    H[Deterministic authorization boundary] -.-> D
~~~

가상의 작업 100건 중 70건이 small model에서 완료, 30건이 large model escalation, small cost 1 단위, large cost 10 단위라면 total=100×1+30×10=400 단위. large-only 1,000 대비 60% 절감 가능. 품질, error cost, false decisions 및 escalation delay를 제외한 모델이며 실제 Nemotron benchmark가 아니다.

### Decision model evaluation

| metric | 이유 |
|---|---|
| confusion matrix | class별 false positive/negative |
| calibration/Brier | probability와 실제 outcome의 일치 |
| abstain rate | uncertainty를 올바르게 escalation 하는지 |
| risk-weighted error | 오류 종류별 비용 |
| task success | end-to-end 결과 |
| latency and cost | small-large routing의 실제 이득 |
| distribution shift | new tasks, formats and languages |
| auditability | evidence, model/version, decision trace |

예: binary probabilities [0.9,0.1]과 labels [1,0]은 synthetic Brier score 0.01. 실행 코드 [portfolio_models.py](portfolio_models.py)에서 계산. 실제 model calibration은 확인하지 않았다.

보안/권한의 최종 enforce는 검증된 application policy가 담당한다. 모델의 confidence 또는 자연어 설명만으로 사용자의 외부 시스템 권한을 승인하지 않는다.

## 6. NeMo training부터 NIM deployment까지의 검증

| 단계 | evidence |
|---|---|
| data | source/license, dedup, train/test split |
| training | seed, hyperparameters, code and environment |
| checkpoint | digest, config, tokenizer |
| export | operator and dtype equivalence |
| runtime | pinned engine/container/profile |
| model eval | reference tasks, quality and robustness |
| service eval | concurrency, p99, timeout, memory |
| release | known limitations, rollback, monitoring |

Export 후 calibration 및 numerical validation은 생략하지 않는다. API와 model outputs가 같더라도 preprocessing 또는 tokenizer가 바뀔 수 있다. containerization은 의존성 추적을 돕지만 host driver와 hardware compatibility를 자동으로 보장하지 않는다.

## 7. Software validation matrix

| ID | 시험 | 요구 증거 |
|---|---|---|
| A01 | artifact manifest | hash/version/license |
| A02 | parser/graph | supported operators |
| A03 | min/opt/max | shape coverage |
| A04 | dtype | per-operator error tolerance |
| A05 | batch edges | output shape and correct values |
| A06 | repeated execution | deterministic contracts |
| A07 | memory | allocations, fragmentation, peak |
| A08 | context length | KV capacity and output validity |
| A09 | scheduler | queue and tail latency |
| A10 | distributed | collective correctness |
| A11 | model quality | matched benchmark and baseline |
| A12 | confidence | calibration and escalation |
| A13 | policy | application authorization correctness |
| A14 | update | regression and rollback |
| A15 | observability | failure count, version and trace |

## 8. 엔지니어링 결론

NVIDIA의 software moat는 GPU 사용을 쉽게 만드는 것뿐 아니라 kernel, compiler, runtime, training, inference service 및 distributed infrastructure의 공동 최적화다. 하지만 software integration이 성능을 개선할수록 version coupling, dynamic shape coverage, precision regressions, deployment portability가 중요한 engineering problem이 된다.

Nemotron 3.5 Decision의 실제 공개는 확인했으나 본 연구에서 weight를 다운로드하거나 실제 benchmark를 재현하지 않았다. Nemotron 4 Super는 발표 당시 예정 상태다. NVIDIA 내부 구현, training data 전체 및 실제 production performance는 미확인이다.

## 원문
- [A1] [Open models announcement, 2026-12-01](https://nvidianews.nvidia.com/news/nvidia-open-models-advance-frontier-for-enterprises-and-industries)
- [A2] [Nemotron 3.5 Decision BF16 model card, 2026-12-15](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-BF16)
- [A3] [Nemotron 3.5 Decision NVFP4 model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Decision-8B-NVFP4)
- [A4] [TensorRT dynamic shapes](https://docs.nvidia.com/deeplearning/tensorrt/latest/inference-library/work-with-dynamic-shapes.html)
- [A5] [TensorRT for RTX dynamic shapes](https://docs.nvidia.com/deeplearning/tensorrt-rtx/latest/inference-library/work-with-dynamic-shapes.html)
- [A6] [TensorRT LLM](https://developer.nvidia.com/tensorrt-llm)
- [A7] [TensorRT LLM documentation](https://docs.nvidia.com/tensorrt-llm/)
- [A8] [NeMo Export-Deploy](https://docs.nvidia.com/nemo/export-deploy/latest/index.html)
- [A9] [NeMo/NIM deployment guide, version 25.07](https://docs.nvidia.com/nemo-framework/user-guide/25.07/deployment/llm/nemo_models/nim.html)
