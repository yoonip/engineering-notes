# Meta 2026 기술 통합 연구 | Meta systems engineering

## 신기술 해설 시리즈 — 권장 읽기 경로

[**Meta의 새로운 기술들: 원리에서 인류에 미칠 영향까지 (13편)**](technology-essays/README.md)

코드나 검증 프로젝트가 아닌 심층 기술 소개입니다. 기술의 필요성, 내부 원리, 설계 철학, 산업적 활용, 경제·사회·인류에 미치는 영향과 미래 발전 조건을 중심으로 합니다.

## 기존 시스템 검증 참고 자료

아래는 이전에 작성한 별도 참고 자료이며, 새로운 기술 해설과는 구분합니다.

기준일: 2026-12-29. 공개 자료 기반의 독립적인 Principal/Staff Engineer 수준 설계 리뷰를 지향한다. 실제 Meta 엔지니어의 내부 판단이나 소속을 주장하지 않는다.

## 핵심 질문
모델 정확도를 넘어 사용자 작업 성공률, 추론 비용, 통신 성능, silicon correctness, fleet goodput, wearable energy까지 어떻게 함께 최적화하고 증명할 것인가?

|공개 날짜|발표|확인 범위|
|---|---|---|
|12-21|Muse Network|[공식 발표](https://about.fb.com/news/2026/12/muse-network-connect-your-muses-and-get-more-done-together/)|
|12-18|2026 highlights|[연간 기술 요약](https://about.fb.com/news/2026/12/meta-2026-highlights-ai-glasses-data-centers-muse-youth-well-being/)|
|12-18|Curse of Corpus|[공식 연구 초록](https://ai.meta.com/research/publications/curse-of-corpus-do-models-reason-beyond-counting-and-composition)|
|12-16|Muse Video 2 / Image 2|[제품 발표](https://about.fb.com/news/2026/12/introducing-muse-image-2-muse-video-2-new-ai-features/)|
|12-09|AI glasses power engineering|[엔지니어링 팟캐스트 소개](https://engineering.fb.com/2026/12/09/production-engineering/battery-life-engineering-for-ai-glasses/)|
|12-07|ASEA|[공식 기술 블로그](https://engineering.fb.com/2026/12/07/ml-applications/from-domain-expertise-to-ai-agents-scaling-ads-inference-fleet-optimization-at-meta/)|
|12-03|Muse Charm|[제품 발표](https://about.fb.com/news/2026/12/meet-muse-charm-the-on-the-go-device-made-just-for-your-muse)|
|10-19|Prometheus|[공식 기술 블로그](https://engineering.fb.com/2026/10/19/data-center-engineering/inside-prometheus-meta-gigawatt-scale-supercluster/)|
|10-12|Muse Wonder / OCP Summit|[모델](https://about.fb.com/news/2026/10/introducing-muse-wonder-models/) · [네트워크](https://engineering.fb.com/2026/10/12/open-source/ocp-summit-2026-powering-ai-with-open-innovations-in-scale-up-scale-out-and-scale-across-networks/)|
|08-24|MTIA 300 / MetaRoCE|[반도체](https://engineering.fb.com/2026/08/24/networking-traffic/mtia-300-meta-training-chip-built-in-nics/) · [transport](https://engineering.fb.com/2026/08/24/networking-traffic/metaroce-rdma-transport-ai-ethernet/)|
|03-11|MTIA 300/400/450/500 roadmap|[공식 자료](https://about.fb.com/news/2026/03/expanding-metas-custom-silicon-to-power-our-AI-workloads/)|

발표 원문 확인일은 2026-12-29이며, 발표 후 수정 날짜·배치 목표와 실측 시점을 구분한다. 공식 newsroom에서 확인한 최신 기술 발표 중심이며 모든 지역/제품 공지를 전수 검토한 것은 아니다.

## 읽는 순서
1. [MTIA silicon, HCCL, HBM, chiplets 및 Post-Silicon 검증](01-mtia-silicon.md)
2. [FPF, IceCube, Tahan, MetaRoCE, Prometheus, reliability](02-fabric-and-prometheus.md)
3. [Muse Network, Wonder, generative media, metric validity, ASEA](03-agent-models-and-asea.md)
4. [AI glasses, Muse Charm, battery, Perfetto, HIL](04-wearables-power.md)
5. [64-case DVP&R](dvpr.csv) — 제안 시험; 실제 제품 검증은 전부 NOT_RUN.
6. [교육용 실행 코드](lab.js) · [실행 결과](lab-results.json) — 44/44 산술·합성 assertion 통과. ChatGPT JavaScript 실행 환경에서 함수 실행; standalone Node CLI 환경 재실행은 별도.

## Full-stack 기술 연결
```mermaid
flowchart TD
  U[Users / wearables / Muse] --> A[Agent services / orchestration]
  A --> M[Models / media / inference]
  M --> R[Runtime / kernels / HCCL]
  R --> H[MTIA / commercial accelerators]
  H --> N[Scale-up / scale-out / scale-across]
  N --> D[Prometheus / data centers / energy]
  D --> O[Telemetry / qualification / goodput]
  H --> O
  M --> O
  O --> V[Engineering review / gates / iteration]
  V --> A
```

## Engineering leadership decision record
|설계 선택|기대 가치|반증 조건 또는 위험|결정|
|---|---|---|---|
|통신 offload|연산과 collective overlap|shared HBM 병목, queue ordering failure|golden/parallel stress 통과 후 채택|
|빠른 chiplet 세대 변경|짧은 time-to-production|package SI·yield·ABI 회귀|reusable qualification matrix 필요|
|멀티플레인 Ethernet|확장·고장 국소화|common-mode failure, reordering|interoperability, tail test 우선|
|효율화 agent|엔지니어 반복 작업 절감|SLO 위반, 잘못된 병목 추론|사람 승인·canary·rollback 유지|
|웨어러블 AI|상시 접근성|battery·thermal·privacy trade-off|energy/task 및 HIL gate|
|agent-to-agent|조율 비용 감소|중복·불명확 commit·권한 범위|mock correctness와 명확한 receipt|
|model benchmark|빠른 quality iteration|shortcut metric|negative control + real task success|

## 검증 상태 / 재현
```sh
cd 제품기술분석_product-technology/meta-systems-engineering-2026
node lab.js
```
코드는 네트워크, 인증 정보, 외부 라이브러리, Meta 제품을 사용하지 않는다. 계산과 작은 in-memory mock이며, 출처의 제조사 보고 수치를 실제 하드웨어에서 재현한 것이 아니다. DVP&R의 acceptance는 설계 제안이고 실제 제품의 사양으로 간주하지 않는다. Lab 결과를 실제 DVP&R PASS로 전환하지 않는다.

## 후속 공개 근거 검토
ISCA 2026 MTIA 300 논문과 HCCL SC26, OCP MetaRoCE compliance, PyTorch torchcomms, FBOSS/SAI, Perfetto documentation의 원문·버전·공개 코드를 조사해 독립적인 재현 범위를 넓힐 수 있다. 실제 시험을 한다면 동일 조건의 evidence bundle(환경, version manifest, log, hash, seed, limits, outcome)이 필요하다. 현장 접근 권한, 하드웨어, 모델 서비스 비용 및 정식 테스트 데이터가 없는 상태에서 제품별 성능·보안·품질에 대한 실제 검증은 미완료이다.
