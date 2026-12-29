# AMD 기술 혁신 22 — Instella-MoE: AI 모델 구조와 하드웨어 공동 설계, 공개 AI의 미래
> 조사일 2026-12-29. 공개 AMD 연구 자료 및 기술 보고서에 기반한 독립 해설. 모델 구현·코드 작성·벤치마크 재실행이 아닌 기술의 의미와 영향에 집중한다.

## 1. 반도체 회사가 직접 AI 모델을 만드는 이유
AMD는 2026년 7월 24일 Instella-MoE를 소개했다. 16B total parameters, token당 2.8B active parameters의 decoder-only 언어 모델로 MI300X·MI325X와 ROCm에서 처음부터 학습했다. 9월 1일 기술 보고서가 공개되었다.[1,2] 모델 그 자체도 성과지만, AMD가 하드웨어 판매를 넘어 학습 시스템, 모델 구조, 소프트웨어 및 재현성까지 하나의 연구 문제로 다룬 점이 중요하다.
가속기의 성능은 AI 연구자가 실제로 학습·추론할 수 있는 software ecosystem에 의해 제한될 수 있다. AMD가 자체 모델을 개발하면 단순 synthetic benchmark에서 발견하기 어려운 memory, communication, distributed training 및 framework 지원 문제를 실제 모델 workload 관점에서 이해할 수 있다. 모델 공개는 연구 생태계와의 접점을 넓히는 전략이기도 하다.

## 2. Sparse Mixture-of-Experts의 설계 철학
Dense transformer에서는 토큰이 각 layer의 전체 dense feed-forward parameters를 사용하는 것이 일반적이다. MoE에서는 routing이 token에 필요한 일부 expert만 선택한다. Instella는 27 decoder layers, hidden size 2048, MoE layer의 shared experts 2개와 64개의 routed expert 중 token별 6개 선택 구조를 제시한다.[1] 이 수치가 전체 모델의 active ratio와 정확히 같은 이유는 아니다. attention, shared layers 등 항상 사용되는 부분이 존재하기 때문이다.

~~~mermaid
flowchart TD
 T["Token representation"] --> A["Attention / context processing"]
 A --> R["Router"]
 A --> S["Shared experts"]
 R --> E1["Selected routed expert"]
 R --> E2["Selected routed expert"]
 R --> EN["Other selected experts"]
 E1 --> C["Weighted aggregation"]
 E2 --> C
 EN --> C
 S --> C
 C --> N["Next decoder layer"]
~~~

Active parameter 수는 계산 비용의 일부를 설명하지만 실제 inference에는 expert weight의 배치·접근, router, attention 및 communication 비용이 존재한다. 16B parameters를 BF16으로 모두 저장하는 ideal weight-only 규모는 32 GB(십진 단위)이며, 2.8B active라고 전체 모델 저장 용량이 5.6 GB가 되는 것은 아니다. 4-bit로 이상적으로 저장하면 8 GB가 되지만 scale metadata, nonquantized layers, KV cache, activation 및 runtime memory를 제외한 값이다.
MoE는 더 넓은 표현 능력을 제한된 token별 계산량으로 제공할 가능성이 있으나, expert가 균일하게 선택되지 않으면 일부 GPU가 병목이 된다. 모델 품질과 workload 분포, 시스템 latency를 함께 보아야 한다.

## 3. Gated Multi-head Latent Attention
Transformer의 attention은 현재 token이 문맥 속 다른 token과 어떤 관계를 갖는지 계산한다. 긴 context에서는 연산 및 key/value state의 memory 비용이 커진다. MLA(Multi-head Latent Attention)는 key/value 정보를 더 작은 latent representation으로 압축해 표현하는 방향의 구조다. 정확한 cache 형식 및 재구성 경로는 모델마다 다르다.

Instella-MoE의 Gated MLA는 attention output에 input-dependent learned gate를 곱한다.[1,2] 이를 일반화하면 attention output a(x)에 gate g(x)를 적용해 g(x)⊙a(x)를 만들고 이후 projection에 전달하는 형태다. Gate가 필요성이 낮은 응답을 완화하는 학습된 선택 역할을 할 수 있다. 이는 attention 정보를 물리적으로 삭제하는 단순 압축과 다르다.

이 기술은 표현력과 효율 사이의 경계를 다룬다. 작은 latent state를 사용하면 memory traffic 및 context storage를 줄일 가능성이 있지만 압축이 과도하면 세부 정보가 손실될 수 있다. Gate는 적절한 response 선택에 기여할 수 있으나 추가 연산과 학습 안정성 문제도 존재한다. 특정 architecture 하나를 모든 transformer에 적용해 같은 이득을 얻을 수는 없다.

## 4. FarSkip-Collective: 모델 자체를 통신에 맞게 바꾼다
일반적인 expert-parallel training에서는 routing 결과에 따라 token activation을 해당 expert가 있는 GPU로 보내고 계산 후 결과를 다시 모은다. GPU 간 교환이 끝나야 필요한 다음 계산이 가능하면 communication bubble이 발생한다. GPU의 연산기는 빠르더라도 필요한 데이터가 도착하지 않으면 idle 상태가 된다.

FarSkip-Collective는 모델 연결 관계를 변경해 현재 및 앞선 partial activation을 활용할 수 있는 구조를 도입하고, 통신과 계산을 더 많이 겹치게 한다는 접근이다.[1,2] 단순히 네트워크 속도를 높이는 것과 달리 계산 의존성 자체를 설계 대상으로 삼는다. 기존 checkpoint의 연결을 임의로 바꿔도 같은 결과가 난다는 뜻은 아니다. 모델 구조와 학습 방식의 공동 설계가 필요하다.

~~~mermaid
flowchart LR
 A["Conventional layer computation"] --> B["Wait for expert exchange"]
 B --> C["Dependent computation"]
 D["Co-designed model dependencies"] --> E["Available partial computation"]
 D --> F["Communication in parallel"]
 E --> G["Combine dependencies"]
 F --> G
~~~

AMD 연구팀은 pretraining에서 12.7% speedup, expert-parallel inference에서 TTFT 최대 39.2% 감소 사례를 보고했다.[1] 특정 구성의 연구 결과이며 일반적 MoE 학습 또는 모든 serving 조건의 보편적 개선율은 아니다. 의존성 변경은 품질과 convergence, 구현 복잡도 및 topology를 함께 고려해야 한다.

이 접근의 장기적 의미는 AI model architecture가 수학적 품질만이 아니라 하드웨어·네트워크의 비용에 맞게 진화할 수 있다는 것이다. 반대로 특정 topology에 지나치게 맞춘 모델은 다른 accelerator에서 효율이 낮아질 수 있다. 공개된 연구로 다양한 시스템에서 비교할 수 있는 것이 중요하다.

## 5. 모델은 하나의 checkpoint에서 완성되지 않는다
AMD가 밝힌 Instella 학습 흐름은 pretraining, mid-training, 4K에서 64K로의 long-context extension, SFT, DPO, RL을 포함한다.[1,2] 공개된 여러 단계의 checkpoint는 모델의 변화 원인을 연구하는 데 가치가 있다.

| 단계 | 주된 역할 | 핵심 한계 |
|---|---|---|
| Pretraining | 언어와 패턴 학습 | 데이터 분포와 품질에 의존 |
| Mid-training | 특정 능력과 데이터 조합 강화 | 이전 능력 저하 가능 |
| Long context | 더 긴 문서 처리 | nominal context와 실질 정보 회수 능력은 다름 |
| SFT | 지시 따르기와 응답 방식 | 예시의 편향을 학습 |
| DPO | 선호 응답의 상대적 확률 개선 | 선호 데이터의 대표성 |
| RL / distillation | 특정 행동·추론 능력 개선 | reward 설계, 과최적화와 일반화 |

Multi-token prediction은 한 번에 여러 다음 token에 관한 학습 신호를 사용하거나 추론에서 후보 생성을 지원하는 계열의 기술이다. 특정 pretraining objective와 speculative decoding 구현을 구분한다. 긴 context 지원은 모든 token에 대해 동일한 reasoning accuracy를 보장하지 않는다.

## 6. 공개 모델 생태계에서 왜 의미가 큰가
가중치만 공개하는 open-weight model과 학습 단계, recipe, code, data mixture까지 제공하는 연구 release는 재현성과 독립 분석의 폭이 다르다. AMD는 Instella-MoE의 단계별 weight·학습 설정·데이터 혼합 정보·code를 공개했다고 설명한다.[1,2] 데이터 mixture 설명이 모든 원본 자료의 자유로운 재배포 권한을 보장하지는 않으므로 각 artifact의 license, 데이터 출처 및 개인정보 조건을 따로 확인해야 한다.

대학과 중소기업은 처음부터 막대한 학습 비용을 쓰지 않고 공개 모델을 기반으로 언어·전문 분야·지역적 요구에 맞춰 연구할 가능성이 있다. 단, 실제 학습을 완전히 재현하기 위한 GPU 시간과 인력의 장벽은 남는다. 공개 자료의 평가 수치가 독립적 재현 결과를 대신하지 않는다. 기술 보고서에서 여러 benchmark의 평균을 보고하더라도 benchmark 구성, 평가 모델과 데이터 contamination, 생성 길이 및 prompt 조건을 확인해야 한다.

## 7. 실제 응용과 산업 변화
| 응용 | 가치 | 남은 문제 |
|---|---|---|
| 기업 문서 검색·질의 | 내부 지식 특화 및 배포 통제 | 사실성, 접근권한, 운영 비용 |
| 교육·다국어 AI | 지역 언어·과목에 맞춘 연구 | 저자원 언어 정확도, 편향 |
| 과학 연구 보조 | 논문·도구·지식의 연결 | 출처 검증, 오류 전파 |
| 공학 설계 보조 | 전문 분야의 설명·추론 | 실제 설계 책임과 안전성 |
| 소규모 AI 제품 | 공개 모델 기반 제품 개발 | 유지보수, 모델/데이터 license |

AMD와 경쟁사의 가속기를 교차 활용할 수 있는 공개 framework는 소비자와 연구자에게 선택권을 넓힐 수 있다. 기업 관점에서는 hardware/software/model 공동 설계 능력과 실제 지원 비용이 경쟁력이다. 반면 개방 모델이 항상 더 정확하거나 더 안전한 것은 아니다. 잘못된 답변, 편향, 데이터 노출, 악용의 가능성이 있으며 실제 사용 목적에 맞는 통제가 필요하다.

## 8. 인류에 대한 잠재적 영향과 한계
AI 접근성이 확대되면 특정 대형 서비스에 의존하지 않는 교육·연구·지역 언어 서비스가 늘 수 있다. 공개 연구의 누적은 성능 수치뿐 아니라 실패 원인과 모델의 한계를 연구할 기회를 제공한다. 그러나 모델 공개 자체가 AI 권력의 분산을 보장하지는 않는다. GPU·전력·데이터·서비스 유통의 집중이 계속될 수 있다. 추론 비용 감소로 사용량이 크게 늘면 전체 에너지 수요도 증가할 수 있다.

## 9. 기술 리더 관점의 결론
Instella-MoE에서 가장 중요한 것은 parameter 경쟁보다 모델 연결 구조를 통신 및 하드웨어에 맞게 설계하고, 이를 공개 연구의 형태로 제공했다는 점이다. future accelerator design에서 compute, memory bandwidth, network topology와 모델 architecture가 분리된 최적화 문제가 아니라 공동 설계 문제가 될 가능성이 크다. 성공은 benchmark 하나가 아니라 실제 연구 재현, 다양한 하드웨어에서의 이식성, 사용자 비용·품질 및 사회적 활용으로 판단해야 한다.

## 공개 자료
1. [AMD ROCm — Instella-MoE, 2026-07-24](https://rocm.blogs.amd.com/artificial-intelligence/instella-moe/README.html)
2. [Instella-MoE Technical Report, arXiv:2609.00791, 2026-09-01](https://arxiv.org/abs/2609.00791)
