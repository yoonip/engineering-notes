# Meta AI fabric, MetaRoCE, Prometheus: 규모와 신뢰성 설계
기준일 2026-12-29. 공식 공개 자료와 독립적인 설계 해석.

## 1. 계층적 네트워크의 필요성
Scale-up은 가속기 간 짧은 고대역폭 도메인, scale-out은 랙/건물 간 병렬 연산, scale-across는 캠퍼스/지역 간 집합 통신을 뜻한다. 이것은 논리적 구분이며 프로토콜 하나로 고정되지 않는다. 트래픽 종류에 따라 bandwidth/latency/failure domain의 비용이 다르므로 tensor parallel을 가까이 배치하고 data parallel을 넓게 배치하는 등의 배치 정책이 중요하다.

```mermaid
flowchart TD
  P[Model parallelism / scheduler] --> A[Accelerator domain: scale-up]
  A --> B[Building fabric: scale-out]
  B --> C[Campus or region aggregation: scale-across]
  A --> T[Link / HBM / thermal telemetry]
  B --> T
  C --> T
  T --> S[Qualification and recovery]
  S --> P
```

## 2. 2026 OCP Summit (10-12)
공식 [N1]에 따르면 IcePack 액체냉각 랙과 IceCube 102.4 Tb/s 스위치, FPF 멀티플레인 fabric, MetaRoCE, OSPA를 공개했다. Tahan은 MTIA 300의 51.2 Tb/s Ethernet scale-up 스위치다. 향후 72-accelerator 랙과 102.4T scale-up 설계는 preview/계획의 지위로 읽는다.

|기술|해결할 문제|설계 trade-off|필요한 시험|
|---|---|---|---|
|IceCube|port density/열|높은 전력밀도, 냉각 의존성|thermal uniformity, throughput per port|
|IcePack|랙 냉각|배관/펌프/정비 비용|flow, leak detection, pump failover|
|FPF|경로 다양성과 대규모 fabric|재정렬, 호스트 제어-plane 복잡성|plane failure, traffic skew, p99|
|Tahan/ESUN|scale-up Ethernet 생태계|interop 및 저지연 요구|collective correctness·tail latency|
|OSPA/SAI/FBOSS|하드웨어 이식성|추상화 누수와 vendor-specific 기능|capability discovery, upgrade/rollback|
|MetaRoCE|AI RDMA transport|endpoint state 및 congestion control|loss/reorder/latency/compliance|

128×800 Gb/s = 102.4 Tb/s, 이는 포트 속도의 합이며 양방향 표기 여부 및 payload goodput을 별도로 확인한다. 216×400 Gb/s = 86.4 Tb/s, [N1]에서 preview된 102.4T ASIC의 모든 raw capacity를 실제 port 배치가 사용한다고 가정하지 않는다. 남는 16T의 구체적 배분은 미확인이다.

FPF의 공개 예는 GPU당 8개의 100G 독립 링크와 2-tier Clos다. 단순 균등분산 모델은 800G 정상, 단일 plane 상실 시 700G (87.5%) 상한을 준다. 실제 트래픽은 transport 재전송·혼잡·재정렬·재수렴으로 더 낮을 수 있다. 8개가 같은 전원/firmware에 의존하면 공통 원인 장애는 독립성이 아니다.

## 3. RDMA 및 collective

RDMA(Remote Direct Memory Access)는 CPU를 데이터 복사 경로에서 줄이고 등록된 메모리와 NIC 간 전송을 지원한다. application lifecycle, memory registration, completion ordering과 IOMMU 보호는 여전히 중요하다. RoCE는 Ethernet 기반 RDMA 계열이며, MetaRoCE는 [N2]에서 별도 AI용 transport와 OCP 규격, reference SW, compliance suite 공개를 발표했다. packet loss에 대한 대응과 endpoint telemetry가 설계 축이다. wire format, NIC 상태기계의 세부 동작은 사양을 별도 확인하기 전 추정하지 않는다.

Ring all-reduce의 균등 메시지 근사에서 rank당 bytes=2(p−1)/p×M, time≈2(p−1)α+2(p−1)M/(pB), α=step latency, B=effective payload rate. p=8, M=1 GB, B=100 GB/s, α=2µs이면 17.528ms. 이상화 수치이며 multi-rail, overlap, congestion은 제외. AllToAll은 skew와 incast가 지배할 수 있다. p50만으로 판단하지 말고 p99/p99.9와 worst rank를 기록한다. PFC/ECN/queue telemetry는 해당 transport에서 지원하는 정의로 비교한다.

## 4. Prometheus (10-19)
공식 [N3]은 첫 단계의 Muse 학습 사용과 약 100만 GPU로의 확장 목표, 액체냉각을 보고한다. 약 100만 GPU는 완성된 현재 규모가 아니다. 공개된 GB200/GB300 rack 플랫폼과 후속 Vera Rubin 계획도 구분한다. 공식 자료의 pretraining goodput >85%, RL >90%와 MTBI 개선(~47k GPU-hours에서 >54k)은 특정 운용 기간의 Meta 보고값이다. 동일 정의와 분모를 갖는 타사 데이터가 없으면 순위를 만들지 않는다.

### goodput과 MTBI
Goodput은 여기서 전체 wall-clock 대비 유효 학습 작업의 비율로 단순화한다. 실제 Meta 측정 정의는 원문을 확인한다. 10시간 중 8.5시간 유효하면 85%. 10만 GPU가 모두 동일 독립 interruption hazard를 가지며 54,000 GPU-hours/event가 일정하다면 aggregate interruption 기대 간격=54,000/100,000 h=32.4분. 실제 replica isolation, event grouping, 공통 장애, job size, failure distribution 때문에 그대로 job MTBI에 적용할 수 없다. 규모가 늘수록 실패를 국소화하는 설계가 중요해지는 이유를 보여주는 교육용 계산이다.

|문제|조기 감지|복구|릴리스 판단|
|---|---|---|---|
|NVLink SI 약화|lane error, recovery trend, diagnostics|정비·부품 교체 후 재검증|정상 링크 수만으로 합격 금지|
|HBM/LPDDR 오류|ECC syndrome, error trend|scrubbing, firmware, quarantine|silent mismatch 검증|
|GPU hang|heartbeat, collective progress|격리, spare, replay/checkpoint|lost-work 시간과 correctness|
|fabric plane 손실|link state, path telemetry|정상 경로 재배치|tail latency/throughput|
|checkpoint storage 병목|write duration/queue|staging/restore|실제 복원과 optimizer 상태 일치|
|열/냉각|junction temp, flow, throttling|부하 제한·정비|thermal soak와 recovery|

Meta는 공개 글에서 NVLink 및 메모리 안정성 개선, parallelism-aware fault isolation, checkpointing 및 spare 전략을 설명한다. 이러한 구조가 규모를 가능하게 하지만 공개 성과를 모든 workload에 외삽할 수는 없다.

## 5. 데이터센터 전력과 TCO
PUE=facility energy/IT energy. 가상의 100 MW IT load, PUE 1.20, 8,760h 연간 고정 가동이라면 1,051,200 MWh. 실제 Prometheus의 계량값이 아니다. 냉각 heat balance P≈ṁc_pΔT, water 가정 c_p=4,186 J/kgK, 100 kW, 10K이면 2.39 kg/s. coolant 조성·압력·pump head·ambient conditions 및 설비 redundancy 제외. 재생 에너지 조달은 시간별 공급과 전력망 연결 용량이 중요하며 PUE만으로 물/탄소를 판단하지 않는다.

Cost per useful GPU-hour = total annualized cost / useful GPU-hours. GPU 가동률과 goodput이 낮으면 peak PFLOPS를 개선해도 비용은 높을 수 있다. 공급 일정·grid connection·cooling·commissioning lead time은 compute roadmap의 critical path다.

2026-12-16 WIRED [N4]는 Meta의 일부 신규 데이터센터 용량 목표에 차질 가능성을 보도했고 회사는 내부 수요 충족 및 상당한 목표 달성을 설명했다. 이는 공식 10월 기술 성공과 다른 범위의 외부 취재로, 최종 12월 말 달성량의 확정이 아니다.

## 6. Qualification design
- topology manifest: GPU/NIC/switch/optic identifiers, lane mapping, cable lengths, firmware matrix, clock source, rack thermal conditions.
- point-to-point size sweep, allreduce/alltoall, full-duplex, mixed traffic, long soak; report application payload vs line rate, p50/p99, repeat counts.
- isolated lab fault conditions: controlled link disable through supported management, reboot recovery, redundant path; verify no silent corruption, bounded retry, rollback. Production changes need authorization.
- physical: BERT/PRBS, eye and jitter margins, insertion loss/return loss, FEC counters, power rail transients, temperature. Test at operating corners using qualified equipment.
- software: NIC driver/firmware/collective versions; differential correctness vs reference; checkpoint restore should match expected training state and RNG semantics.
- release: canary cohort, confidence intervals, configuration freeze, rollback and event classification. Do not hide missing logs as PASS.

## 7. Sources
[N1] https://engineering.fb.com/2026/10/12/open-source/ocp-summit-2026-powering-ai-with-open-innovations-in-scale-up-scale-out-and-scale-across-networks/
[N2] https://engineering.fb.com/2026/08/24/networking-traffic/metaroce-rdma-transport-ai-ethernet/
[N3] https://engineering.fb.com/2026/10/19/data-center-engineering/inside-prometheus-meta-gigawatt-scale-supercluster/
[N4] https://www.wired.com/story/meta-is-struggling-to-meet-its-own-data-center-targets/
[N5] https://about.fb.com/news/2026/02/meta-nvidia-announce-long-term-infrastructure-partnership/
