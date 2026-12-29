# AMD 기술 혁신 23 — FastFlow, HIP EP와 Ryzen AI Halo: 개인이 소유하는 AI 컴퓨터의 등장
> 조사일 2026-12-29. AMD의 실제 공개 기술과 독립적인 엔지니어링 해석을 구분한다. 직접 코드 작성, 설치, 성능 측정은 이 글의 목적이 아니다.

## 1. 새로운 기술은 무엇인가
개인용 컴퓨터에서 생성형 AI를 사용하는 경우 과거에는 원격 서버의 대형 모델을 API로 호출하는 방식이 일반적이었다. 최근에는 단순한 소형 모델 실행을 넘어 큰 모델의 추론, 문서 검색, 이미지 이해, 도구 사용까지 PC 내부에서 수행하려는 시도가 확대되고 있다. AMD의 Ryzen AI Max 계열 하드웨어와 FastFlow 소프트웨어는 이를 위한 하나의 기술 경로다.

| 날짜 | 발표 | 기술의 의미 |
|---|---|---|
| 2026-10-12 | 차세대 Ryzen AI Halo Developer Platform 소개 | Ryzen AI Max+ PRO 495, 최대 192 GB 통합 메모리 구성 |
| 2026-11-09 | Microsoft Project Zenith의 Halo 적용 발표 | 준비된 Windows 개발 환경 |
| 2026-11-13 | FastFlow v1.0.13 공개 | 기존 NPU 경로에 HIP EP 기반 GPU 경로 추가 |
| 2026-11-19 | AMD의 FastFlow GPU 기술 설명 | 통합된 local runtime/API와 초기 접근용 GPU 기능 |
| 2026-12-09 | Qwen4-35B-A3B 공개 당일 지원 설명 | HIP EP v0.5.4와 양자화 모델, speculative decoding |

[1–5]의 공개 자료를 기준으로 한다. 192 GB는 특정 차세대 Halo 구성의 최대 통합 메모리이며, 모든 Ryzen AI 제품이 그 용량을 제공하는 것은 아니다. GPU 경로의 초기 접근 상태와 지원 제품/OS를 확인해야 한다.

## 2. 통합 메모리는 왜 중요한가
전통적인 PC에서 CPU는 시스템 DRAM, 독립 GPU는 자체 VRAM을 주로 사용한다. 모델이 VRAM에 들어가지 않으면 일부 데이터를 시스템 메모리에 두거나 여러 장치에 배치할 수 있지만 전송·스케줄링 비용이 증가한다. 통합 메모리 APU에서는 CPU와 GPU가 시스템 메모리 자원을 공유하는 방향으로 설계할 수 있다. 단일 주소 공간, physical memory pool의 공유, cache coherence, zero-copy는 서로 다른 개념이다. 통합 메모리라는 단어만으로 모든 allocation이 복사 없이 처리된다고 결론 내리지 않는다.

~~~mermaid
flowchart TD
 U["User application / local AI agent"] --> C["CPU: orchestration, documents, logic"]
 U --> R["Inference runtime"]
 R --> G["GPU: parallel tensor computation"]
 R --> N["NPU: supported low-power AI workloads"]
 C <--> M["Unified system memory pool"]
 G <--> M
 N <--> M
 M --> S["Local storage and model files"]
~~~

대용량 통합 메모리는 높은 용량을 필요로 하는 모델에서 중요한 장점이 될 수 있다. 35B parameters의 모델을 이상적인 INT4 weight-only 표현으로 저장하면 17.5 GB가 필요하다. 실제로는 scale, embedding, 일부 고정밀 weight, runtime reserve, context state 등이 추가된다. 300B parameter 모델의 이상적 INT4 weight-only 크기는 150 GB다. 따라서 AMD가 최대 192 GB의 Halo에서 300B급 모델 지원 가능성을 내세운 것은 용량 관점에서 이해할 수 있지만, 모든 300B 모델이 임의의 context에서 높은 속도로 동작한다는 뜻은 아니다.[1]

대역폭과 용량은 다른 지표다. GDDR/HBM 기반 독립 GPU는 높은 전용 대역폭과 연산 능력을 제공할 수 있으며, 통합 APU는 대용량 공유 메모리와 비용·전력·공간의 균형을 제공하는 방향이다. 여러 AI 모델을 동시에 구동하면 OS, CPU, GPU, NPU 및 display가 같은 메모리 자원을 경쟁할 수 있다.

## 3. FastFlow가 해결하려는 것은 소프트웨어의 분절이다
AMD의 FastFlow SDK 소개 [6]에는 FastFlow, IRON, HRX가 등장한다. FastFlow는 모델을 실행하고 서비스하는 application layer, IRON은 NPU를 위한 MLIR 기반 저수준에 가까운 programming abstraction, HRX는 지원 workload를 load/execute하는 runtime layer다. 11월에는 GPU를 활용하는 HIP EP 경로가 FastFlow에 추가되었다.[3]

~~~mermaid
flowchart LR
 A["Local apps / compatible API"] --> F["FastFlow: tokenization and generation"]
 F --> N["Supported NPU backend"]
 F --> O["ONNX Runtime GenAI + HIP EP"]
 O --> I["MLIR compilation / graph optimization"]
 I --> H["hipBLASLt and HIP kernels"]
 H --> G["AMD GPU"]
 N --> X["XDNA NPU"]
~~~

HIP EP는 ONNX Runtime의 execution provider로서 지원되는 ONNX graph를 AMD GPU에서 효율적으로 실행하도록 하는 계층이다. MLIR은 다양한 수준의 중간 표현을 활용해 tensor graph와 저수준 연산의 변환을 표현할 수 있는 compiler infrastructure다. 예를 들어 tensor layout, fusion, operator selection 및 memory allocation의 효율을 높이는 최적화가 가능하다. 지원되지 않는 연산과 model variant가 존재할 수 있으며 공개 SDK가 모든 graph의 실행을 보장하지 않는다.

NPU와 GPU를 동일한 API에서 선택할 수 있으면 개발자는 application 전체를 다시 작성하지 않고 지원되는 backend를 바꿀 가능성이 생긴다. 그러나 runtime 선택 비용, graph compatibility, precision 차이, operator fallback, memory pressure의 영향은 남는다. 하나의 API와 하나의 하드웨어 실행 엔진은 같은 개념이 아니다.

## 4. Qwen4-35B-A3B 사례: 로컬 AI가 어디까지 발전했는가
AMD의 12월 9일 공개 글 [4]은 Qwen4-35B-A3B의 INT4 모델과 HIP EP 실행 결과를 제공한다. 해당 모델은 35B total / 약 3B active인 multimodal MoE로 소개된다. Ryzen AI Max+ 395에서 제조사가 보고한 decode throughput은 plain decode 약 63.8 tokens/s, MTP 적용 95.9 tokens/s, DFlash2 speculative decoding 적용 시 최고 사례 109.5 tokens/s다. 32K 입력에서 TTFT 14.54 s 사례도 제시한다. 구체적인 prompt, 생성 길이, thinking mode 및 측정 조건이 다르므로 숫자를 모든 모델과 상황의 평균으로 해석하지 않는다.

### 4.1 Prefill과 decode가 다른 이유
Prefill은 입력 문맥을 처리해 내부 state를 만든다. 긴 입력에서 계산량과 memory 사용량이 늘어난다. Decode는 이미 처리한 context state를 활용해 다음 token을 반복 생성한다. autoregressive dependency로 인해 일반적으로 새 token의 생성은 이전 결과에 의존한다. MoE는 token마다 일부 experts를 활성화하지만 전체 weight의 저장과 routing 비용은 남는다.

Qwen4의 공개 설명에는 일부 attention 구조의 효율화와 MoE가 포함된다.[4] 지원 context가 매우 길더라도 전체 문서의 정확한 이해, 처리 가능 memory, TTFT, reasoning quality는 별개의 지표다. 1M token 지원 표기를 실제 PC에서 모든 입력을 즉시 처리한다는 뜻으로 읽지 않는다.

### 4.2 Speculative decoding의 의미
Draft가 여러 candidate token을 제시하고 target model이 이를 검증하는 방식은 target의 순차 실행 비용을 줄일 가능성이 있다. MTP는 모델 자체의 추가 예측 경로를 활용할 수 있으며, DFlash2는 공개 article의 별도 drafter 사례다. 예측 수락률이 높고 verification 비용이 낮으면 이득이 커진다. 반대로 복잡한 문맥에서 수락률이 낮으면 draft 계산과 memory 비용 때문에 이득이 줄 수 있다. algorithm에 따라 생성 분포의 보존 조건을 확인해야 하며 속도 증가 자체가 답변 정확도의 향상을 의미하지는 않는다.

AMD 공개 성능은 실제 제품 활용 가능성을 보여주는 근거지만 제조사 측정이다. 독립적인 사용자 전체의 sustained performance, 배터리 소모, 동시 실행 성능, 1M context 결과까지 증명하지는 않는다.

## 5. 개인용 AI의 실제 활용
| 활용 분야 | 로컬 실행의 잠재적 가치 | 실제로 해결해야 할 문제 |
|---|---|---|
| 교육 | 인터넷 연결이 불안정한 지역에서 자료 설명·번역·학습 보조 | 콘텐츠 품질, 지역 언어, 하드웨어 보급 |
| 접근성 | 음성·문서·화면의 보조 처리와 개인 맞춤 | 잘못된 안내의 위험, 입력 데이터 관리 |
| 공학 | 기밀 설계 문서의 내부 검색·개발 보조 | 회사 정책과 사실성, 자료 접근권한 |
| 의료·법률 사무 | 민감 문서를 외부 서버에 보내지 않고 보조 처리할 가능성 | 적법한 관리, 전문가 확인, 의료기기 해당성 |
| 창작 | 모델을 사용자가 선택하고 데이터 흐름을 통제 | 저작권과 모델 품질, 전력 |
| 엣지 산업 | 현장 네트워크 장애에도 일부 추론 지속 | 실시간성·환경·장기 유지보수 |

로컬 추론은 네트워크 왕복이 필요 없는 작업에서 응답성과 privacy 관리의 선택지를 늘린다. 다만 local agent가 cloud 도구나 외부 API를 사용하거나 telemetry를 전송하는 경우 모든 데이터가 기기에 남는 것은 아니다. local 실행은 접근권한, 디스크 암호화, 업데이트 관리, application isolation과 함께 설계해야 한다.

## 6. 산업적 가치와 경쟁 구도
데이터센터 모델은 거대 모델, 대규모 배치, 빠른 업데이트 및 중앙 관리에 강점이 있다. 로컬 모델은 사용자별 private context와 offline availability, 통신 비용 및 자원 통제를 장점으로 가질 수 있다. 실제 시장은 둘 중 하나가 사라지기보다는 업무의 복잡도, 비용 및 민감도에 따라 local/cloud가 분업하는 hybrid AI가 유력한 시나리오다.
Apple의 unified-memory SoC, Intel의 CPU/GPU/NPU 기반 AI PC, NVIDIA 독립 GPU 및 local inference 플랫폼 등과 경쟁할 수 있다. 각 제품의 용량, memory bandwidth, framework support, 소비 전력, 가격 및 model quality를 실제 동일 조건에서 비교하지 않고 승자를 확정하지 않는다.

## 7. 인류에게 중요한 이유와 미래의 제약
개인 기기가 의미 있는 AI 능력을 갖추면 AI 사용의 전제였던 지속적 인터넷, 중앙 서비스 및 반복적인 API 비용을 일부 줄일 수 있다. 연구자와 교사, 작은 기업, 장애인 및 네트워크가 열악한 지역의 사람들이 더 적합한 서비스를 이용할 가능성이 생긴다. 다른 한편으로 대용량 memory가 탑재된 비싼 PC가 보급의 전제라면 접근 격차가 다시 발생할 수 있다. 기기 수명, 제조에 드는 자원, local power와 발열, 소프트웨어 지원 종료도 중요하다.
Local AI가 중앙 서비스의 모든 safety mechanism을 자동으로 제공하는 것은 아니다. privacy와 통제권이 커지는 대신 사용자와 공급자의 유지보수·보안·출력 책임도 커질 수 있다.

## 8. 엔지니어링 리더 관점의 결론
핵심 혁신은 NPU의 TOPS 하나가 아니다. 대용량 메모리, 이종 연산 엔진, 효율적인 모델 구조, backend portability, 사용하기 쉬운 local runtime이 결합되면서 개인 컴퓨터의 역할이 달라지는 것이다. 향후 판단할 지표는 모델의 실제 사용 가능 용량, 고정된 품질에서의 end-to-end latency/energy, model support와 업데이트, 사용자 데이터의 통제권이다.

## 공개 자료
1. [AMD — Next Ryzen AI Halo, 2026-10-12](https://www.amd.com/en/blogs/2026/meet-the-next-amd-ryzen-ai-halo.html)
2. [AMD — Project Zenith, 2026-11-09](https://www.amd.com/en/blogs/2026/project-zenith-comes-to-amd-ryzen-ai-halo-ready-to-code.html)
3. [FastFlow GPU integration, 2026-11-19](https://www.amd.com/en/developer/resources/technical-articles/2026/fastflow-now-runs-on-amd-gpus.html)
4. [Qwen4-35B-A3B on Ryzen AI Max, 2026-12-09](https://www.amd.com/en/developer/resources/technical-articles/2026/day-0-qwen4-35b-a3b-on-amd-ryzen-ai-max.html)
5. [AMD — Hyperloom client extension, 2026-12-15](https://newsroom.amd.com/news/amd-hyperloom-expands-to-select-radeon-gpus-and-ryzen-ai-max/)
6. [AMD — Introducing FastFlow SDK](https://www.amd.com/en/developer/resources/technical-articles/2026/introducing-fastflow-sdk.html)
