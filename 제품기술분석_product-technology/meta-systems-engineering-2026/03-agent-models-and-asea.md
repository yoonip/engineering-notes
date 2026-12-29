# Muse Network, Wonder, generative media 및 ASEA: 시스템/AI 검증 리뷰
2026-12-29 | 독립 분석. 비공개 모델 구조나 내부 API를 가정하지 않는다.

## 1. 가장 최근 발표: Muse Network (12-21)
공식 [A1]에 따르면 개인 Muse를 연결하여 일정·프로젝트·follow-up을 조율하고 공유 spaces를 제공한다. 연결 상대, 공유 정보 범위, 승인에 관한 사용자 제어와 암호화된 에이전트 간 채널을 설명한다. 이것은 단순 챗봇을 넘어 여러 사용자의 agent state와 작업의 조정 문제로 이동한다.

```mermaid
flowchart TD
  U1[User A] --> A[Agent A]
  U2[User B] --> B[Agent B]
  A --> P[Policy and consent boundary]
  P <--> C[Coordination channel]
  C <--> B
  P --> T[Approved tools / external actions]
  T --> L[Receipts / audit events]
  L --> U1
```

이 그림은 설계 리뷰를 위한 개념도이며 Meta 내부 구현은 아니다. 권한 판단은 모델 생성 텍스트가 아니라 독립적인 정책 집행 계층이 맡는 것이 바람직하다. 사용자의 승인 취소·권한 변경이 이미 대기 중인 작업에도 적용되는지 검증한다. 채널 암호화는 전송 중 기밀성을 지원하지만 목적 외 공유 방지나 모든 저장소 암호화까지 자동 보장하지 않는다.

### 분산 시스템 관점
Agent job: proposed → consented → executing → committed / failed / canceled / uncertain. 네트워크 timeout은 상대편 실패를 뜻하지 않는다. 외부 작업이 수행되었지만 응답만 유실되면 중복 결제·일정 중복이 생길 수 있다. 요청 idempotency key, durable receipt, reconciliation과 명시적인 불확실 상태가 필요하다. 서로 다른 서비스 간 exactly-once를 쉽게 약속할 수 없다. 동시 수정에는 versioning, conflict resolution 및 명시적 소유권이 필요하다.

|검증|기대 조건|
|---|---|
|승인 거절/취소|허용되지 않은 외부 작업 0건|
|동일 job 중복 전달|논리적 효과 중복 없음 또는 수동 reconciliation|
|상대 연결 철회|이후 공유 차단 및 캐시 정책 준수|
|부분적 일정 변경|다른 사람의 미승인 변경 없음|
|외부 도구 timeout|실패와 상태 불명확을 구분|
|긴 작업|중간 결과/중지/복구 상태 일관|

안전하게 통제된 mock 환경에서 평가한다. 실제 개인 데이터, 타인의 계정, 실제 결제 시스템은 실험 대상으로 사용하지 않는다.

## 2. Muse Wonder / Muse Spark
[A2,A3] 10월 12일 Wonder 및 Wonder Full 공개는 agentic 업무의 성능과 제품 적용에 초점을 둔다. Spark 등 모델 계열과 분리해 모델 성능, 서비스 도구 연결, user memory, 권한 정책을 별도로 평가한다. Parameter count, training dataset, model architecture, routing, hidden chain-of-thought, inference topology는 공식 공개를 확인하지 못했으므로 추측으로 채우지 않는다.

벤치마크 설계: task family별 stratified sample(일정, 문서, 코딩, 검색, 파일 정리 등 mock 업무), frozen tools, environment/version hash, deterministic grader, human adjudication. 결과는 final-answer 정확도와 실제 task state success를 별도 기록한다. 비용 지표: token 수, tool call 수, end-to-end latency, p95, cancellation time, correct-task cost. 성공률을 비교하려면 동일 허용 도구·시간·비용·환경과 failure handling을 사용한다. 단일 benchmark로 프런티어 모델의 모든 능력을 판단하지 않는다.

## 3. 12-18 연구: Curse of Corpus
[A4] 공식 초록은 process reward model의 step-level AUROC가 corpus composition과 step position에 의해 부풀려질 수 있음을 지적한다. pooled AUROC의 많은 비교가 corpus 사이에서 발생한다면 모델이 reasoning을 실제로 읽지 않아도 높은 점수를 얻을 수 있다. 초록의 pooled 비교에서 corpus-only scorer가 훈련된 verifier를 상회한 사례가 있어, 이 지표를 단독 release gate로 사용해서는 안 된다.

독립 교육용 반례: corpus A에서 positive 90, negative 10; corpus B에서 positive 10, negative 90. A=1, B=0이라는 corpus-only score는 각 corpus 내부 AUROC=0.5인데 pooled AUROC=0.9다. A positive vs B negative 승리 8,100쌍, 동일 corpus tie 1,800쌍의 절반 900점, 분모 10,000. reasoning text를 전혀 이용하지 않아도 이 결과가 나온다. lab 스크립트로 계산한다. 해당 논문 데이터 재현이 아니다.

제안 release metrics: matched-group 평가, corpus-only/position-only negative controls, held-out task distribution, final answer correctness, paired comparison, uncertainty intervals. Step labels의 오류 전파 정책에 따라 metric이 달라지는지 sensitivity analysis를 수행한다. 논문 전체의 방법과 split·confidence interval을 별도로 검토하기 전에는 본문이 독립 replication은 아니다.

## 4. Muse Video 2 / Image 2 (12-16)
[A5]는 Video 2의 개별 클립 최대 30초, 영상과 동기화된 음향, 장면 연결과 편집 및 API 접근을 설명한다. 모델의 diffusion/transformer 선택, latent representation, 훈련 데이터 구성은 미공개 또는 여기서 검증하지 않았다. 분석은 제품 입력/출력 계약에 초점을 둔다.

검증: identity continuity(동일 캐릭터·의상), geometry/occlusion, temporal stability, edit locality, lip-sync, audio timing, physics consistency, request adherence, latency/cost. A/B 평가를 무작위화하고 reviewer agreement, 장르별 편향과 실패 사례를 기록한다. 각 clip 평균 점수가 좋더라도 scene boundary artifact는 별도로 측정한다. 워터마크와 출처 표시는 정상 콘텐츠 처리에서 보존 여부를 평가하고, 무단 제거/우회 절차는 다루지 않는다.

## 5. ASEA: Ads Serving Efficiency Agent (12-07)
[A6]에서 밝힌 핵심은 기존 검증 도구와 엔지니어 판단을 agent orchestration으로 확장하는 것이다. 첫 4개월 동안 ads inference capacity efficiency 목표의 약 2/3에 기여했다고 보고했으며, 한 팀은 비슷한 인프라 규모에서 요청당 compute가 두 배인 모델을 배치했다. 이는 전체 Meta 비용 2/3 절감이나 latency 2배 개선을 뜻하지 않는다.

```mermaid
flowchart LR
  M[Telemetry / config / load test] --> D[Unified evidence]
  D --> A[Coordinator]
  A --> S[Specialized analysis]
  S --> Q[Proposed change + evidence]
  Q --> H{Human approval}
  H -->|yes| C[Canary with SLO]
  H -->|no| X[No change]
  C --> V{Health acceptable?}
  V -->|yes| G[Gradual rollout]
  V -->|no| R[Rollback]
```

설계 목표는 allocated capacity 최소화가 아니라 reliability constraints 아래 cost 최소화다. 가상의 M/M/1 queue E[T]=1/(μ−λ). μ=100 req/s, λ=80이면 50ms, λ=95이면 200ms. utilization 80%에서 95%로 갈 때 mean latency는 4배다. 현실 inference는 service distribution과 batching, multi-resource queues가 다르므로 이 수치는 설명용이다. Autoscaling에 CPU, accelerator, memory bandwidth, queue depth, traffic skew 및 warmup을 같이 반영한다.

SLO 예시(가상): error rate ≤0.1%, p99 ≤100ms, successful req/s ≥ baseline−1%, load mix matched. canary 전후 단순 비교는 시간대 편향이 있어 paired baseline/control 또는 randomized cohort 사용. 미달 즉시 rollback, peak traffic 재검증, holdout hardware/model types, false-positive/false-negative 비용을 기록한다. 개별 추천의 효과를 단순 합산하지 말고 상호 작용을 고려한다.

## 6. 리더 관점 핵심
발견 자동화가 검증 비용을 앞지르면 병목은 증거의 생성 및 검토가 된다. Agent의 실제 가치가 없는 경우 NO_CHANGE를 반환하게 하고, SLO를 만족해도 모니터링 공백/분모 불명확이면 HOLD. 최적화 제안, 검증 실행, 승인 권한을 분리한다. 측정 데이터와 생성된 해석의 provenance를 남긴다.

## Sources
[A1] https://about.fb.com/news/2026/12/muse-network-connect-your-muses-and-get-more-done-together/
[A2] https://about.fb.com/news/2026/10/introducing-muse-wonder-models/
[A3] https://ai.meta.com/research/
[A4] https://ai.meta.com/research/publications/curse-of-corpus-do-models-reason-beyond-counting-and-composition
[A5] https://about.fb.com/news/2026/12/introducing-muse-image-2-muse-video-2-new-ai-features/
[A6] https://engineering.fb.com/2026/12/07/ml-applications/from-domain-expertise-to-ai-agents-scaling-ads-inference-fleet-optimization-at-meta/
