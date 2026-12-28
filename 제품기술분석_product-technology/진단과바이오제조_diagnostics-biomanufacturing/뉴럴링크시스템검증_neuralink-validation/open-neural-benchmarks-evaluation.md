# 공개 신경 디코딩 벤치마크: NLB·FALCON·Brain-to-Text·재현성

**2026-12-28 | Research ML / Validation Lead 관점의 독립 공개 연구 분석.** [통합 목차](README.md). Neuralink의 사전학습 연구를 독립적으로 평가할 방법론을 학습하기 위해 공개 벤치마크를 비교한다. 실제 Neuralink 학습 자료 및 모델에 접근하지 않았다. 이 문서의 실험은 합성 데이터의 수치 검증에 한정한다.

## 1. 각 벤치마크가 답하는 질문

| 벤치마크 | 핵심 목표 | 데이터 및 평가 범위 |
|---|---|---|
| Neural Latents Benchmark (NLB) 2021 [1] | 신경 집단 활동의 잠재 표현 | 7개 데이터셋, 4개 연구 과제·뇌 영역을 포괄하는 공식 설명 |
| FALCON 2024 [2,3] | 날짜 변화에 따른 디코딩 안정성 | 운동·의사소통 관련 5개 데이터셋 |
| Brain-to-Text Benchmark '24 [4] | 신경 기록의 텍스트 변환 | 공개 기준 데이터와 경쟁 평가 |
| Neuralink 자체 연구 [5] | 회사의 실제 사용자 및 신경 인터페이스 기술 연구 | 독립 공개 벤치마크 결과와 직접 동일시 불가 |

2026년 12월 확인한 NLB 공식 페이지는 EvalAI 제출이 2026년 1월 종료됐다고 명시한다. 코드 및 연구 자료 학습과 현재 리더보드 제출 가능성은 구분한다. FALCON은 공식 사이트에서 장기 공개 평가 자원으로 설명되지만 실제 제출을 수행하지 않았다.

## 2. 잠재 표현 모델의 연구 목표

신경 집단의 관측 X에 대해 낮은 차원 또는 구조화된 잠재 상태 Z를 추정할 수 있다. 그러나 입력 재구성 및 관측되지 않은 채널의 예측과 행동 예측은 다른 과제다.

```mermaid
flowchart LR
 A[연구용 신경 관측 X] --> B[표현 모델]
 B --> C[잠재 표현 Z]
 C --> D[관측 예측 및 재구성]
 C --> E[행동 관련 평가]
 D --> F[각각의 지표]
 E --> F
```

| 모델 계열 | 질문 |
|---|---|
| PCA | 분산의 주요 선형 방향은 무엇인가? |
| Factor analysis | 공유 잠재 성분과 관측 잡음을 분리할 수 있는가? |
| State-space model | 시간 변화의 구조를 추정할 수 있는가? |
| Autoencoder | 입력을 압축·재구성할 수 있는가? |
| Self-supervised | 라벨이 없는 관측에서 일반화되는 표현을 학습하는가? |
| Supervised decoder | 지정한 정답 행동 또는 텍스트를 추정하는가? |

NLB에서 유용한 모델이 반드시 실시간 제품의 가장 좋은 모델은 아니다. 평가 자료, 행동 과제, 시간적 인과성, 지연과 실제 기능은 별도 문제다.

## 3. FALCON: 미래 날짜의 교정 문제

FALCON은 여러 날의 신경 기록에서 과거 날짜와 미래 날짜의 성능을 분리한다 [2,3]. 충분한 학습 자료를 제공하는 held-in days와 제한된 자료를 제공하는 held-out days의 평가를 구분한다.

```mermaid
flowchart LR
 A[과거 세션: 학습 및 선택] --> B[동결 모델]
 C[미래 세션의 허용된 교정 자료] --> D[선택적 적응]
 B --> D
 D --> E[미래 세션의 독립 평가]
 B -. zero-shot 평가 .-> E
 E --> F[성능·교정량·지연 비교]
```

| 방법 | 정의 | 유의점 |
|---|---|---|
| Zero-shot | 미래 세션의 라벨 교정 없이 평가 | 사전학습 자료 범위 |
| Few-shot | 정해진 소량의 교정 자료 사용 | 교정 분모 및 비용 |
| Test-time adaptation | 평가 시 허용된 정보로 적응 | 실제 접근 가능한 정보 및 인과성 |
| Oracle | 비교를 위한 풍부한 자료의 상한적 조건 | 배포 현실성은 별도 |
| Held-out days | 미리 분리한 미래 날짜 | 같은 참가자 및 새로운 참가자 구분 |
| Held-out participant | 참가자 자체를 분리 | 환자 간 일반화 질문 |

공식 FALCON 평가 설명 [3]은 held-out 성능을 주요 목표로 두고 정규화된 prediction latency를 함께 보고한다. 평가 처리시간/입력 지속시간이 1 이하라는 값만으로 실제 제품의 end-to-end deadline을 만족했다고 해석하지 않는다.

## 4. Brain-to-Text Benchmark '24의 교훈

Willett et al.의 2024년 12월 사전출판 [4]은 참가 모델의 개선 요인을 비교한다. 여러 디코더의 결과와 언어 모델을 결합한 접근이 큰 정확도 개선에 기여했으며, 당시 RNN 기준 모델을 학습하는 방식의 개선도 중요했다고 보고한다. Transformer 또는 state-space 모델이 모든 데이터에서 항상 우수하다는 결론은 아니다.

| 비교 축 | 필요한 조건 |
|---|---|
| Neural-only vs LM-assisted | 언어 모델 사용 여부 |
| Greedy vs beam | 탐색 조건과 계산 비용 |
| Offline vs streaming | 미래 정보 허용 여부 |
| Text normalization | 토큰 및 오류 산정 정의 |
| Vocabulary | 평가 문장·언어·어휘 범위 |
| Calibration | 사용자별 자료량 |
| Error analysis | 대체·삽입·삭제 및 의미 |
| Runtime | 하드웨어·batch·지연 |

언어 모델이 출력 문장을 자연스럽게 만들더라도 사용자의 실제 의도를 보존하는지 평가해야 한다. 실제 사용자의 말로 보이는 내용과 생성 모델의 제안을 구분하는 것은 의료·접근성 설계에서 중요하다.

## 5. R²와 기준선

연속 예측의 R²=1−SSE/SST에서 SSE는 예측 오차 제곱합, SST는 평가 정답의 기준 평균에 대한 제곱합이다. 일정한 정답에서 SST가 0이면 일반적인 식의 분모가 정의되지 않는다.

가상 정답 [0,1,2,3]에서 정확한 예측은 R²=1이고 정답 평균 1.5의 상수 예측은 R²=0이다. [3,2,1,0]처럼 반대 예측을 사용하면 R²=-3이다. R²가 항상 0~1에만 존재한다는 가정은 틀리다. 지표별로 평균 계산, 평가 축, 참가자/날짜 가중치를 명시한다.

| 지표 | 묻는 질문 |
|---|---|
| MSE/RMSE | 예측값과 정답의 수치 차이 |
| R² | 정답 평균 기준에 대한 오차 개선 |
| Correlation | 두 값의 변화 관계 |
| WER | 텍스트의 편집 오차 |
| Coverage | 유효 결과의 비율 |
| Calibration time | 적응에 필요한 비용 |
| Runtime ratio | 입력 지속시간 대비 처리시간 |

Correlation이 높아도 예측의 크기나 bias가 맞지 않을 수 있다. 여러 지표를 함께 해석해야 한다.

## 6. 데이터 누출과 과대평가

| 문제 | 예 | 필요한 검토 |
|---|---|---|
| Random window split | 인접 시간 창이 학습·평가에 섞임 | 시간 블록 분할 |
| Preprocessing leakage | 전체 자료로 평균·표준편차 계산 | 학습 자료에서만 fit |
| Calibration leakage | held-out 정답을 선택에 사용 | 허용 범위 기록 |
| Participant leakage | 같은 참가자가 양쪽 집단에 포함 | 연구 질문별 분리 |
| Hyperparameter leakage | 최종 시험 결과 반복 사용 | 독립 평가 보존 |
| Benchmark overfitting | 공개 리더보드에 반복 최적화 | 외부 독립 평가 |
| Noncausal operation | 미래 관측을 사용 | 실제 스트리밍 조건과 비교 |

```mermaid
flowchart TD
 A[원자료 및 연구 질문] --> B[평가 단위와 분할 정의]
 B --> C[Train]
 B --> D[Validation]
 B --> E[Holdout]
 C --> F[전처리 fit 및 학습]
 D --> G[모델 선택]
 F --> G
 G --> H[동결]
 E --> I[독립 평가]
 H --> I
 I --> J[결과·실패·결측 보고]
```

## 7. 재현 가능한 연구 산출물

| 산출물 | 내용 |
|---|---|
| Dataset card | 원자료 출처·라이선스·대상 |
| Split manifest | 세션 및 참가자 기준 |
| Preprocessing config | 단위·표현·학습 적용 경계 |
| Baseline | 독립 비교 모델 |
| Environment | toolchain, dependency, hardware |
| Metric implementation | 정의·분모·빈 데이터 처리 |
| Runtime report | batch, 시간, 장치 |
| Result manifest | 모델·코드·자료 revision |
| Error analysis | 조건별 실패 및 불확실성 |
| Limitations | 임상 또는 제품 적용 범위 |

이 문서에서 공개 자료의 접근 조건을 확인하되 실제 인간 신경 데이터를 다운로드하거나 재배포하지 않는다. 공개 가능성은 라이선스, 개인정보, 연구 윤리 및 사용 조건과 별개로 검토한다.

## 8. 리드 검토 매트릭스

| ID | 항목 | 근거 |
|---|---|---|
| N01 | 연구 질문 | 재구성/행동/임상 분리 |
| N02 | 데이터셋 버전 | 라이선스 및 출처 |
| N03 | 분할 | 독립 참가자·시간 |
| N04 | 전처리 | 학습 경계 |
| N05 | 적응 | 허용 자료량 |
| N06 | 인과성 | 평가 입력 경계 |
| N07 | 정답 정의 | 단위 및 시각 |
| N08 | 지표 | 분모와 예외 |
| N09 | 모델 선택 | 검증과 최종 평가 구분 |
| N10 | 장기 성능 | 날짜별 분포 |
| N11 | 지연 | 실행 조건 |
| N12 | 누락 | 유효성 및 분모 |
| N13 | baseline | 비교 가능성 |
| N14 | 데이터 보호 | 조건 및 승인 |
| N15 | 주장 범위 | 독립 연구와 제품 구분 |

## 9. 참고 자료

1. [Neural Latents Benchmark 공식 사이트](https://neurallatents.github.io/) — NLB 2021 및 2026 제출 종료 안내.
2. [FALCON 공식 사이트](https://snel-repo.github.io/falcon/) 및 [NeurIPS 2024 논문](https://papers.nips.cc/paper_files/paper/2024/hash/8c2e6bb15be1894b8fb4e0f9bcad1739-Abstract-Datasets_and_Benchmarks_Track.html).
3. [FALCON evaluation](https://eval.ai/web/challenges/challenge-page/2319/evaluation).
4. [Brain-to-Text Benchmark '24: Lessons Learned](https://arxiv.org/abs/2412.17227).
5. [Neuralink 공식 연구 목록](https://neuralink.com/updates/research/).

공식 소개와 연구 초록을 분석했으며 실제 벤치마크 참가, 전체 모델 훈련, 임상 자료 검증을 수행하지 않았다. 합성 실험은 지표의 계산과 예외를 보여줄 뿐 실제 연구 리더보드 점수가 아니다.
