# SpaceX 차세대 컴퓨팅·반도체 제조·우주 시스템

> **2026-12-29 신기술 해설:** [NVIDIA×SpaceX Kyber Galaxy — 우주 AI 데이터센터의 미래](스페이스X와엔비디아_KyberGalaxy_우주AI데이터센터의미래.md)에서 12월 1일의 공동 발표, 연산 아키텍처, 산업적 가치와 인류·환경 영향을 심층 설명합니다.
## Starmind / AI1 · Terafab · PLP · Akoustis · Silicon reliability · Solar · EVA · Rideshare

조사 및 개정 기준: 2026-12-28 KST. 공개 기술 발표, 제조사 제품 페이지, 기관 자료, SEC 공시, 직무 설명과 독립 연구의 공개 초록을 근거로 작성한 기술 리더 관점의 독립 분석이다. 실제 SpaceX 내부 보고서나 자격시험 결과가 아니다. 채용 공고는 업무 범위와 개발 의도를 뒷받침하지만 해당 공정의 양산 성숙도나 내부 제품 채택을 입증하지 않는다.

- [기존 SpaceX 기술 포트폴리오](스페이스X핵심기술포트폴리오_spacex-technology-portfolio.md): Falcon·Dragon·Starlink·Mobile·광통신·ASIC.
- [Starship 완전 재사용 심화판](스타십V3완전재사용기술리뷰_starship-v3-flight16-engineering-review.md): V3, 비행 결과, 운영 및 검증.
- [오프라인 계산 및 데이터 품질 실습](spacex-nextgen-engineering-lab.mjs).
- 표기: **F** 공개 사건·문서, **M** 공표 사양, **T** 개발 목표, **J** 직무 설명, **A** 독립 해석, **H** 가상 교육 데이터, **U** 미확인.

## 0. 기술 리더 요약: 기존 우주 운송을 넘어 컴퓨팅과 제조로

| 분야 | 확인한 새로운 공개 근거 | 별도 검증이 필요한 사항 |
|---|---|---|
| Starmind/AI1 | AI 컴퓨팅 위성의 공표 설계, 별도 조직의 개발 업무 [N01,N02] | 실제 우주 연산, 서비스 품질·수명·비용 |
| Gigasat | Bastrop 생산 시설과 2027년 말부터의 생산 확대 계획 [N01] | 생산 승인·실제 생산량 및 품질 |
| Terafab | SpaceX·Tesla 공동 반도체 시설 발표와 2028년 양산 목표 [N03,N04] | 실제 공정 개발, SRAM 시험 칩, 수율 및 양산 |
| 패키징 | 내부 패키징·조립 개발 및 PLP 관련 직무 [N05–N07] | 패키지 구조, 공정별 성능, 양산 수율 |
| 실리콘 검증 | 신뢰성, ATE, DFT, 검증 직무 [N08–N10] | 실제 제품별 검증 성과 및 시험 적용 범위 |
| RF 필터 | Akoustis 자산 인수 완료 공시, XBAW 제품 [N11,N12] | 특정 Starlink 제품의 적용 부품 및 물량 |
| 위성 전력·열 | 제조사 및 NASA의 공개 기술 설명 [N13–N16] | 특정 위성 형상의 실제 전력·열·수명 실측 |
| EVA | Polaris Dawn에서 신규 우주복 및 광통신 실증 [N17,N18] | 장기간 독립 운용 및 향후 임무별 자격 |
| Rideshare | Transporter-18의 130개 탑재물 [N19] | 각각의 후속 배치 및 고객 임무 성과 |
| 지상 서비스 | V5 단말, Transit 서비스 공개 사양 [N20,N21] | 지역별 고객 실측·가용성 |
| 환경·천문학 | 회사의 밝기 저감 연구 및 ESA의 2026년 환경 자료 [N22,N23] | 독립 관측 및 장기 환경 영향 |

[A] 전략적 연결점은 대량 우주 운송 → 위성 및 지상 장비 제조 → 전력·광·RF·반도체 → 고객 서비스이다. 그러나 사업 계획의 크기와 기술 완성도는 같은 지표가 아니다.

~~~mermaid
flowchart TB
  T[우주 운송] --> S[위성 플랫폼]
  S --> L[Starlink 통신]
  S --> A[Starmind AI 컴퓨팅 개발]
  F[Terafab 계획] --> C[Logic·Memory·패키지]
  P[Bastrop 제조·실리콘 조립] --> C
  R[RF 소자 및 필터] --> L
  C --> L
  C --> A
  E[태양전지·전력·열관리] --> S
  L --> Q[고객 서비스와 증거]
  A --> Q
  Q --> M[제품·공정 개선]
~~~

# Part I. Starmind: 우주 기반 AI 컴퓨팅

## 1. AI1의 공개 설계와 프로그램 범위

SpaceX는 AI1을 태양광 발전을 이용하는 위성 기반 컴퓨팅 제품으로 소개하며 결과 전송을 위해 Starlink 광 연결을 활용한다는 구상을 공개했다. [N01]

| 공개 항목 | AI1 공표값 | 해석 |
|---|---:|---|
| 전개 높이 | 30 m | 제조사 설계값 |
| 전개 폭 | 75 m | 전체 형상 설명; 태양전지 유효 면적 아님 |
| 최대 compute payload 전력 | 250 kW | 최대 전력, 전체 위성의 평균 전력 아님 |
| 평균 compute payload 전력 | 175 kW | 공표 컴퓨팅 평균; 서비스 유효 성능 아님 |
| vehicle efficiency | 75 kW/t | 회사 표기; 분모/평균·최대 기준 불명확 |
| 칩 공급업체 | 모듈형·공급사 비종속 목표 | 특정 실제 탑재 칩과 메모리 미확인 |
| Gigasat | 2027년 말부터 확대 목표 | 계획, 달성된 생산량 아님 |

M: 공표 사양. 실제 발사된 AI1의 장기간 실측 전력, 처리 성능, 방사선 오류, 방열 성능, 원격 AI 서비스 결과를 조사 자료에서 확인하지 못했다. 두 전력 수치와 75 kW/t를 이용해 실제 위성 질량을 단정하지 않는다.

## 2. 지상 데이터센터와 우주 컴퓨팅의 시스템 경계

| 구성 | 지상 데이터센터 | 우주 컴퓨팅의 일반 과제 |
|---|---|---|
| 에너지 | 전력망·발전·저장 | 태양광 발전·저장 및 전력 공급의 지속성 |
| 냉각 | 공기 또는 액체 계통과 외기 방열 | 내부 열 전달과 외부 복사 방열 |
| 서버 | 시설 내 설치 및 유지보수 | 운용 중 물리적 교체의 제약 |
| 데이터 | 광섬유·스위치·외부망 | 광 링크와 지상망을 포함한 복합 서비스 |
| 하드웨어 환경 | 통제된 시설 조건 | 진공·온도 변화·방사선·이동 환경 |
| 비용 | 토지·전력·설비·장비·운영 | 제조·운송·우주 운용·수명 종료·지상망 |
| 신뢰성 | 부품·랙·시설·지역 수준 | 장비·위성·별자리·지상 서비스 수준 |

~~~mermaid
flowchart LR
  I[고객 입력 및 작업] --> N[지상·우주 통신 서비스]
  N --> C[컴퓨팅 하드웨어]
  P[전력 공급] --> C
  C --> H[발생 열과 열 전달]
  H --> R[외부 방열]
  C --> D[결과와 품질 기록]
  D --> N
  N --> O[사용자 결과]
~~~

기술 리더는 AI 모델의 초당 연산 수치뿐 아니라 실제 서비스의 유효 처리량, 데이터 이동 비용, 실패 복구, 자산 수명을 함께 평가해야 한다. 실제 Starmind 내부 토폴로지, 메모리 종류, GPU 모델, 프로세서 ISA와 구현은 공개 사양으로 확인되지 않는다.

## 3. AI 연산과 메모리·데이터 이동

| 개념 | 실제 공학적 의미 |
|---|---|
| FLOPS | 부동소수점 연산율; 정밀도와 연산 종류 명시 |
| TOPS | 초당 연산 횟수; 데이터 형식과 연산 정의 필요 |
| Memory bandwidth | 메모리에서 이동 가능한 데이터량/시간 |
| Memory capacity | 저장할 수 있는 데이터 총량 |
| Arithmetic intensity | 데이터 이동량 대비 연산량 |
| Latency | 요청부터 결과까지 경과 시간 |
| Utilization | 명시된 자원의 사용 비율 |
| Useful work | 고객에게 전달된 유효 결과 |
| Energy per task | 특정 작업을 완료하는 데 소비한 에너지 |

Roofline model의 일반 원리는 연산 자원의 최대 능력과 메모리 대역폭의 상호 제약을 설명한다. 최대 FLOPS가 높아도 작업이 메모리 또는 통신에 의존한다면 같은 비율로 성능이 증가하지 않는다.

[H] 일반 실험실 데이터 처리기에서 100 GFLOPS의 공칭 연산 성능과 10 GB/s의 공칭 메모리 대역폭이 있다고 가정하면 산술 강도 2 FLOP/byte의 작업에서 이상적 모델 상한은 20 GFLOPS이다. 실제 실행 시간·캐시·정밀도·데이터 이동의 조건은 생략한 예시이며 AI1의 성능을 추정하지 않는다.

## 4. AI inference와 training을 구별하는 이유

| 작업 | 중요한 제약 |
|---|---|
| Training | 데이터 공급, 모델 업데이트, 병렬 작업의 동기화, 체크포인트 |
| Inference | 모델 적재, 요청 분포, 지연 및 응답 품질 |
| Batch inference | 요청을 묶어 처리할 때의 처리량과 대기시간 |
| Interactive inference | 고객 체감 지연 및 서비스 가용성 |
| Checkpointing | 작업 상태 저장과 복구에 드는 데이터·시간 |
| Model lifecycle | 모델 버전·데이터·결과 추적성 |

[N02,N24]의 Starmind 개발 직무는 지상 컴퓨팅과 우주 위성용 전자장비의 서로 다른 업무 범위를 포함한다. 지상 랙·BMC·스위치 관련 업무를 모두 우주에 탑재된 하드웨어라고 해석하면 안 된다.

## 5. 전력과 에너지의 단위 해석

W는 에너지 사용률이며 Wh는 시간 동안 소비한 에너지이다. 175 kW와 250 kW의 비교는 공표 전력의 비율이며 실제 이용률 또는 AI 모델의 속도가 아니다.

[H] 일반 지상 장비가 평균 175 W로 2시간을 작동했다면 0.35 kWh를 사용한다. 실제 AI1의 전체 위성 소비량이나 전력 저장량을 계산하는 예가 아니다. 전원 변환 손실과 통신·열관리 등 컴퓨팅 외 부담은 별도 계측해야 한다.

## 6. 진공에서의 열관리: "차가운 우주"와 "쉬운 냉각"은 다르다

NASA의 공개 열관리 자료 [N14,N25]에 따르면 외부 진공에는 대류로 열을 운반할 주변 공기가 없으며 기체 내부에서 열을 전달한 후 복사로 외부에 방출하는 체계를 고려해야 한다.

| 기술 | 일반적인 역할 | 검토 관점 |
|---|---|---|
| Thermal interface material | 접촉면의 열 전달 개선 | 접촉·재료·노화 |
| Heat spreader | 열을 더 넓은 면적으로 전달 | 온도 분포 및 접합부 |
| Heat pipe | 내부 작동 유체의 상변화 등으로 열 수송 | 적용 환경과 수명 |
| Fluid loop | 유체를 이용한 내부 열 전달 | 시스템 전력·유체·품질 |
| Radiator | 외부로 열 복사 | 표면 상태·흡수 및 방사 특성 |
| Sensor | 온도 등 상태 관측 | 교정·데이터 품질·관측 위치 |

~~~mermaid
flowchart TD
  A[반도체에서 발생하는 열] --> B[패키지 및 접촉면]
  B --> C[열 전달 및 확산]
  C --> D[방열 표면]
  D --> E[복사로 열 방출]
  F[외부에서 들어오는 복사 에너지] --> D
  B --> G[온도 및 상태 관측]
  C --> G
  D --> G
~~~

복사열전달에는 절대온도, 표면 방사율, 주변과의 복사 교환 등이 관계한다. 단순 방사 모델의 결과가 실제 위성의 냉각 면적이나 성능을 정하는 것은 아니다. 실제 제품은 형상, 전개 구조, 유체 계통, 외부 열 유입, 안전 여유 및 수명 검증이 필요하다. SpaceX가 공표한 냉각 부대 전력 감소는 독립 실측이 확인되기 전까지 주장/목표로 기록한다.

## 7. 태양 동기 궤도와 일조에 관한 표현 검증

제조사 [N01]는 지속적으로 태양광을 이용하는 설계 방향을 설명한다. 하지만 태양 동기 궤도(SSO)라는 이름 자체가 모든 상황의 무식(일식 없음)을 보장하지 않는다. 시간과 실제 궤도·기하 조건에 따라 다르며, 특정 제품의 발전·저장 설계와 실측 일조 기록은 별도 증거가 필요하다.

독립적 비교 대상으로 Google Research가 2025-11-04 공개한 Project Suncatcher [N26]를 검토했다. 이 연구도 태양광 기반 위성·TPU·광 링크의 미래 인프라를 탐색한다. 양사 모두 공개 연구·개발 단계의 계획과 기술 방향을 제시하며 동일 조건에서 완성된 상업 운용 시스템의 우열을 입증하지 않는다.

| 비교 | Starmind | Project Suncatcher |
|---|---|---|
| 공개 목적 | 우주 기반 AI 컴퓨팅 및 지구 서비스 | 우주 AI 인프라의 확장 가능성 연구 |
| 칩 | 공급업체 비종속 모듈 목표 | TPU 연구 |
| 광통신 | Starlink 연계 목표 | 위성 간 자유공간 광통신 연구 |
| 상태 | 제품 구상 및 개발 업무 | 공개 연구 프로젝트 |
| 공통 미해결 | 실물 환경, 데이터 전달, 전력·열, 서비스 비용, 수명 | 동일 종류의 증거 필요 |

## 8. Gigasat과 운영 경제성

SpaceX의 AI1 제품 페이지는 Bastrop에서 AI 위성을 대규모 생산할 공장과 2027년 말부터의 확대를 제시한다. [N01] 해당 자료는 실제 납품 수량·제조 수율·정상 운용 시간을 제공하지 않는다.

| 비용 축 | 실제 계산에 필요한 근거 |
|---|---|
| 제조 | 양품 비용, 자재, 재작업 및 생산 수율 |
| 운송 | 실제 적재·인도 비용 |
| 에너지 | 유효 서비스에 필요한 전력 및 저장 |
| 전자장비 | 칩·메모리·모듈의 수명과 교체 |
| 데이터 서비스 | 실제 유효 처리량과 네트워크 비용 |
| 자산 수명 | 운용·열화·고객 서비스 기록 |
| 종료 | 수명 종료와 환경 책임 비용 |

단순히 태양광의 구매 비용이 없다는 이유로 총소유비용이 낮다고 결론 내리지 않는다. 고객이 요구하는 작업의 정확도, 지연, 서비스 가용성과 단위 작업 비용을 같은 조건에서 평가해야 한다.

# Part II. Terafab 및 반도체 후공정

## 9. Terafab: 공식 발표와 일정의 분리

SpaceX의 2026-08-06 발표 [N03]는 Grimes County의 첨단 반도체 제조 시설 계획을 소개했다. 논리·메모리 소자 제조, 패키징 및 시험의 통합을 목표로 한다. 공개 발표의 부지와 계획 규모는 실제 장비 반입 및 양품 생산 능력과 다르다.

| 날짜 | 근거 | 기술적 성격 |
|---|---|---|
| 2026-04 | Austin 연구용 fab 착공을 8월 공식 발표에서 언급 | 회사가 보고한 연구 시설 진행 |
| 2026-08-06 | Grimes County의 Terafab 계획 발표 | 프로젝트 개발 방향 |
| 2026-10-20 | Reuters가 2027년 5~6월 SRAM 시험 칩 목표 보도 | 내부 목표, 미완료 |
| 2028년 3분기 전후 | Reuters가 양산 목표와 불확실성을 보도 | 장래 목표 |
| 1 TW급 | 장래 연간 컴퓨팅 생산 목표 | W 기반 컴퓨팅 규모의 사업 표현; 실제 fab 소비전력 아님 |

[N04]. 특정 공정 노드, 실제 웨이퍼 월 생산량, 정상 가동 수율, 고객 제품별 제조 일정을 임의로 추정하지 않는다.

## 10. 반도체의 설계부터 제품까지

~~~mermaid
flowchart LR
  D[제품 요구·IC 설계] --> W[웨이퍼 공정]
  W --> T[웨이퍼 시험]
  T --> K[다이 및 패키징]
  K --> F[최종 검사]
  F --> B[보드 및 시스템 통합]
  B --> O[제품 운영]
  O --> E[품질 및 설계 피드백]
  E --> D
~~~

| 기술 계층 | 대표 개념 | 산출물 |
|---|---|---|
| Front-end | 논리·메모리 설계 및 트랜지스터 형성 | 웨이퍼의 소자/회로 |
| BEOL | 칩 내부 금속 배선 | 칩 내 인터커넥트 |
| Wafer test | 웨이퍼 단계 전기 검사 | 다이별 데이터 |
| Assembly & packaging | 칩 보호, 외부 연결, 열·기계 인터페이스 | 패키지 |
| Final test | 패키지의 전기 및 기능 시험 | 검사 기록 및 판정 |
| Board-level validation | 실제 회로기판에서의 기능 확인 | 보드 검증 결과 |
| System-level validation | 실제 제품 요구의 통합 검증 | 제품 수준 증거 |

SpaceX의 Bastrop 실리콘 조립·패키징 개발과 Terafab의 장래 웨이퍼 제조 계획은 별도의 기술 단계다. 패키징 시설을 갖춘다고 첨단 트랜지스터 제조가 이미 이루어졌다는 뜻은 아니다.

## 11. 왜 초기 공정 개발에 SRAM 시험 칩이 사용되는가?

SRAM(Static Random-Access Memory)은 전력이 유지되는 동안 상태를 저장하는 메모리다. 반복 셀 구조를 대규모로 배치하기 때문에 집적도·불량 분포·전기 특성·공정 균일성을 연구하는 시험 구조로 활용될 수 있다. [N04]

| 검토 대상 | 의미 |
|---|---|
| 셀의 전기 특성 | 읽기/쓰기 및 상태 유지 관련 관측 |
| 배열 수준 결과 | 대량 셀의 통계적 데이터 |
| 공정 분포 | 여러 웨이퍼·로트·위치에서의 특성 |
| 불량 분류 | 계측 오류, 제조 결함, 설계 문제의 구분 |
| 시험 칩의 기능 | 해당 연구 구조의 실물 기능 확인 |
| 상용 제품 | 별도의 설계, 신뢰성, 수율 및 고객 적합성 |

시험 칩의 성공은 실제 AI 프로세서 또는 대용량 메모리의 양산 자격을 증명하지 않는다. 내부 셀 회로나 공정 조건을 알고 있다는 주장이 아니다.

## 12. Bastrop의 패키징·PCB·태양전지 관련 공개 업무

SpaceX의 Silicon Assembly 직무 [N05], Sr. Silicon Packaging Process Engineer [N06], Sr. Materials Engineer [N07]에는 조립·패키징, 웨이퍼 관련 공정, 재료, 제조 및 계측 등 업무가 제시되어 있다. 공식 채용 목록에서도 PCB·silicon·solar 관련 분야가 분리되어 있다. [N27]

| 업무 축 | 공개된 기술 분야 | 근거 해석 |
|---|---|---|
| 실리콘 조립 | 패키징, 검사, 제조 | 채용 자료에 나타난 내재화 방향 |
| PLP | 패널 공정 및 유전체 재료 | 개발 업무; 실제 패키지 구조 미확인 |
| PCB | 기판 제조, 품질 및 공정 | 제품 제조의 별도 단계 |
| 태양전지 | 소자 및 재료 개발, 장비 검증 | 개발·제조 업무 |
| 제조 데이터 | 생산 추적, 수율, 공정 데이터 | 관리 업무; 수치 미확인 |

Texas 환경 관련 문서의 검색 요약도 있었으나 원본 PDF 접근에 실패해 페이지를 직접 검증하지 못했다. 해당 PDF의 상세 문구나 공정 허가 내용을 본 결론의 근거로 사용하지 않았다.

## 13. Fan-in, Fan-out, WLP, PLP, SiP

패키징의 핵심은 실리콘 다이에서 외부 연결을 제공하고 환경·기계적 보호와 열 경로를 확보하는 것이다. Fan-out은 다이 면적 밖으로 I/O 연결을 확장하는 개념이다. Fraunhofer IZM와 imec의 기술 설명 [N28,N29]에 근거한다.

| 방식 | 구조적 특징 | 주요 기술 검토 항목 |
|---|---|---|
| Wire bonding | 와이어를 이용한 전기 연결 | 연결 구조·기생성분·신뢰성 |
| Flip chip | 다이의 접속면과 패키지의 직접 연결 | 접속 품질·열기계 환경 |
| Fan-in WLP | 다이 면적 내 I/O 재배치 | 면적과 연결 수의 제약 |
| Fan-out WLP | 재구성 웨이퍼에서 외부 I/O 확장 | 배선·재료·정렬 |
| Fan-out PLP | 패널 단위로 확장한 패키징 | 대면적 균일성·변형·수율 |
| SiP | 서로 다른 기능의 복수 소자 통합 | 전기·열·기계·검사 인터페이스 |

~~~mermaid
flowchart TB
  C[반도체 다이] --> A[패키지 내부 전기 연결]
  A --> R[RDL 등 연결 구조]
  R --> X[외부 I/O]
  X --> P[PCB]
  C --> H[패키지 열 전달]
  H --> P
  A --> M[제조·품질·신뢰성 기록]
~~~

이 그림은 일반적인 관계도이며 SpaceX 패키지의 실제 적층·치수·회로를 나타내지 않는다.

## 14. RDL과 패널 제조의 trade-off

Redistribution Layer(재배선층)는 소자의 연결 지점과 외부 I/O 사이를 연결하는 금속·절연 구조이다. 패널 단위 제조는 처리 면적을 확대할 기회를 주지만 대면적 변형, 정렬, 균일성 등의 검토 부담도 함께 증가한다.

| 이슈 | 원인 또는 의미 | 필요한 일반 증거 |
|---|---|---|
| Warpage | 여러 재료의 열·기계적 변형 차이 | 형상 측정·제품별 기록 |
| Die shift | 조립 과정의 상대적 위치 변화 | 위치 데이터 및 검사 기록 |
| Delamination | 계면 분리 | 구조 건전성 검사 |
| RDL open/short | 전기적 연결의 이상 | 전기 검사 및 원인 분석 |
| Voids | 구조 내부의 비의도적 빈 공간 | 비파괴 및 재료 분석 |
| Solder reliability | 반복 환경에서 접속부 상태 | 조건을 명시한 수명 증거 |

2024년 논문 Liang et al. [N30]의 공개 초록은 공정과 FOPLP의 휨 및 신뢰성 관계를 연구했다. 연구의 구체적인 재료와 시뮬레이션 결과를 SpaceX의 공정으로 전이하지 않는다.

## 15. 패키징 양산의 수율·원가

[H] 일반 패키징 교육 예제에서 패널마다 1,000개의 후보가 있고 920개가 첫 검사에 적합하면 최초 합격률은 92%다. 패널 크기가 커진다고 최종 적합품 수가 동일 비율로 늘지는 않는다. 다이 수율, 공정 단계, 검사 비용, 면적당 균일성, 재작업 및 폐기율이 함께 영향을 준다.

| 지표 | 의미 |
|---|---|
| Known good die | 해당 단계에서 정해진 검사에 적합한 다이 |
| Package yield | 지정된 패키징 및 검사 단위의 적합품 비율 |
| Good units per panel | 패널당 실제 적합품 수 |
| Cost per good unit | 비용을 실제 적합품 수로 나눈 값 |
| Lot genealogy | 웨이퍼·패널·패키지·시험 로트 간 연결 |
| NPI | 신제품 도입 과정 |

Known good die 역시 모든 장기 신뢰성 문제를 배제한다는 의미는 아니다. 실제 공정 수율과 원가는 공개 자료에서 확인되지 않았다.

# Part III. 실리콘 신뢰성·검증 및 RF 소자

## 16. SpaceX 실리콘 신뢰성 팀의 공개 업무

SpaceX의 Electrical Engineer, Silicon Reliability Test 직무는 웨이퍼·패키지 단위 신뢰성 평가, 가속 수명 시험, 고장 원인 분석 및 양산 지원을 명시한다. [N08]

| 용어 | 일반적인 의미 | 검증 해석 |
|---|---|---|
| HTOL | High Temperature Operating Life, 고온 동작 수명 | 기능·성능 열화 및 시험 조건 |
| LTOL | Low Temperature Operating Life, 저온 동작 수명 | 저온 조건과 관련된 수명 평가 |
| TDDB | Time-Dependent Dielectric Breakdown | 전기적 스트레스에 의한 절연막 열화 |
| ECM | Electrochemical Migration | 전기화학적 이동에 따른 도전 경로 및 절연 문제 |
| EM | Electromigration | 전류에 따른 금속 원자 이동 |
| BTI | Bias Temperature Instability | 바이어스·온도에 따른 소자 특성 변화 |
| HCI | Hot Carrier Injection | 에너지 높은 캐리어에 의한 소자 열화 |

ECM과 EM은 서로 다른 현상이다. 공고에 열거된 시험과 일반적인 추가 신뢰성 개념을 구별한다. 내부 시험 온도·전압·시간·합격 기준·실제 가속 모델은 미확인이다.

## 17. 검증과 검사: Pre-silicon, DFT, ATE, Post-silicon

~~~mermaid
flowchart TB
  A[제품 및 칩 요구] --> B[RTL·설계 검증]
  A --> C[DFT]
  B --> D[제작된 실리콘]
  C --> D
  D --> E[ATE 및 생산 검사]
  D --> F[Post-silicon 기능·성능 검증]
  F --> G[보드·시스템 검증]
  E --> H[생산 품질 데이터]
  G --> I[제품 수준 증거]
  H --> J[설계·공정 리뷰]
  I --> J
~~~

| 분야 | 목적 | 산출물 |
|---|---|---|
| RTL verification | 설계와 요구사항 대조 | 테스트, assertion, coverage |
| DFT | 제조된 회로의 검사 가능성 | 테스트 구조 및 설계 검증 |
| ATPG | 모델링된 결함 검사를 위한 패턴 생성 | 패턴 및 커버리지 보고 |
| ATE | 자동 전기·기능 검사 | 검사 결과, 불량 분류 |
| Post-silicon validation | 실제 실리콘의 사용 기능 및 특성 | 형상·환경·계측·시험 기록 |
| Silicon reliability | 시간이 지남에 따른 소자·패키지 품질 | 시험 및 분석 기록 |
| Product engineering | 수율·품질·고객 제품 지원 | 양산 데이터와 변경 추적 |

[N09,N10]의 ASIC 검증 및 DFT 직무는 pre/post-silicon, ATE 및 산업용 시험 표준 경험을 언급한다. 특정 Starlink 제품의 테스트 접근 구현이나 내부 패턴은 공개 자료에서 확인하지 못했다.

## 18. 공개 업무에서 확인할 수 있는 표준과 도구

| 명칭 | 산업 일반 범위 |
|---|---|
| UVM | SystemVerilog 기반 검증 방법론 |
| Functional coverage | 의도한 기능·시나리오를 관측했는지 평가 |
| Code coverage | 코드 구조 중 실행된 부분의 지표 |
| IEEE 1149.1 | 테스트 접근 및 boundary scan 관련 표준 |
| IEEE 1500 | 내장 코어의 시험 접근 관련 표준 |
| IEEE 1687 | 내장 계측 기기에 대한 접근 관련 표준 |
| Tessent | 제조 검사·DFT 관련 상용 도구군 |
| ATE | 반도체 자동 시험 장비 |
| C/C++·Python·Tcl | 업무에 따라 코드, 테스트 및 자동화 작성 |

공개 직무에 등장하는 기술과 내부 제품별 실제 적용 여부는 다르다. 학습자는 일반 교육용 SoC·FPGA나 실험실 데이터에서 요구사항 추적, 데이터 무결성, 측정값 분포, 입력 검사와 재현성을 연습할 수 있다. 실제 회사 제품의 접근·시험이나 비공개 테스트 정보를 얻는 활동은 포함하지 않는다.

## 19. 방사선에 의한 전자장비 변화

NASA JSC 및 NEPP 자료 [N15,N31]를 바탕으로 우주 환경의 주요 방사선 영향 종류를 분리한다.

| 용어 | 의미 | 성격 |
|---|---|---|
| TID | Total Ionizing Dose, 누적 전리선량 | 장기간 누적 영향 |
| TNID/DDD | 비전리선량 및 변위 손상 관련 영향 | 소자 재료의 누적 변화 |
| SEE | Single-Event Effects | 한 입자에 의해 발생하는 다양한 영향 |
| SEU | 저장 상태가 바뀌는 단일 사건 | 논리 데이터 변화 |
| SET | 신호의 일시적 변화 | 순간적 동작 변화 |
| SEL | 래치업 현상 | 심각한 전기적 영향 가능 |
| RHA | Radiation Hardness Assurance | 관련 요구와 증거를 연결하는 활동 |

부품이 rad-hard로 소개되었다고 모든 방사선 영향에 완전히 면역인 것은 아니다. 적용 환경·수명·소자·동작 조건에 따라 다른 자격 근거가 필요하다. 특정 SpaceX 칩의 방사선 허용값, 보호 구성, 취약 지점 또는 운용 조건을 추정하지 않는다.

## 20. ECC·데이터 무결성·SDC를 구별하는 법

| 개념 | 설명 |
|---|---|
| Parity | 데이터의 일부 오류를 검출하는 부가 정보 |
| ECC | 제한된 오류를 검출하거나 정정하는 코드 계열 |
| CRC | 데이터 전송·저장 오류 검출에 쓰는 검사값 |
| Corrected error | 정정되었다고 기록된 오류 |
| Detected uncorrectable error | 검출되었지만 정정되지 않은 오류 |
| SDC | 오류가 검출되지 않은 채 잘못된 결과가 남는 현상 |
| End-to-end integrity | 입력부터 실제 최종 결과까지 무결성 평가 |

ECC가 적용되었다고 모든 데이터 경로에서 SDC가 없다고 판단할 수 없다. 적용 범위와 오류 모델이 다르며 실제 제품의 오류 분포 및 결과가 필요하다. 부록 코드의 데이터 예시는 가상의 기록 집계를 대상으로 하며 장비에 오류를 주입하지 않는다.

## 21. Akoustis 인수: RF 반도체와 소자 제조

2025-05-15 SEC에 게재된 Akoustis 발표 [N11]는 SpaceX의 완전 소유 자회사 Tune Holdings가 법원 승인 거래를 통해 Akoustis의 실질적으로 모든 자산을 취득했다고 설명한다. 이는 사업 자산 거래의 완료 증거이지 모든 기존 법인 지분의 일반적인 인수 또는 특정 RF 필터의 Starlink 탑재 증거가 아니다.

Akoustis의 XBAW 공개 기술 [N12]는 압전 재료와 MEMS 계열 공정을 사용하는 BAW 필터 기술이다. 제조사 소개는 1.5~20 GHz 범위의 기술 적용 가능성을 강조한다. 개별 제품의 정확한 대역과 성능은 데이터시트별로 달라진다.

| 개념 | 뜻 |
|---|---|
| RF front end | 안테나와 무선 신호처리 사이의 장비 |
| SAW | Surface Acoustic Wave, 표면 탄성파 |
| BAW | Bulk Acoustic Wave, 체적 탄성파 |
| Piezoelectric effect | 전기적·기계적 물리량의 결합 |
| Resonator | 특정 주파수 부근에서 강한 응답을 보이는 소자 |
| Filter | 필요한 주파수 영역을 선택적으로 통과시키는 기능 |
| Insertion loss | 통과 경로에서 발생하는 신호 손실 |
| Rejection | 필요하지 않은 대역 신호의 억제 |
| Q factor | 공진계의 에너지 저장과 손실 관계 |
| Coupling | 전기·음향 변환의 결합 정도 |

~~~mermaid
flowchart LR
  A[무선 신호] --> F[RF 주파수 선택 기능]
  F --> B[다른 RF 및 신호처리 기능]
  M[압전 재료·공진 소자] --> F
  P[패키징·전기 연결] --> F
  F --> Q[전기 특성·제조·품질 검증]
~~~

소자 물리 및 제조의 공개 개론을 설명한 것으로 회사의 상세 필터 설계나 위성 통신 채널 설정을 제공하지 않는다.

## 22. RF 필터와 패키징의 시스템 가치

RF 필터는 단독으로 연결 서비스의 전체 품질을 보장하지 않는다. 필터의 특성, 안테나·다른 회로와의 연결, 패키지, 온도와 제품 사용 환경을 통합적으로 평가해야 한다.

| 관점 | 일반 검토 증거 |
|---|---|
| Device physics | 공진 소자의 측정값과 재료 특성 |
| RF performance | 공표 데이터시트와 독립 측정 |
| Package | 접속·환경 및 제조 품질 기록 |
| Yield | 로트 및 검사별 적합품 분포 |
| System | 실제 고객 제품에서의 연결 품질 |

SpaceX의 RF 필터 사업 관련 공개 공고에는 GGI/flip-chip 등 조립 업무도 나타난다. [N32] 이것은 개발·공정 업무 범위에 관한 정보이며 Starlink V5나 AI1에 실제 동일 부품이 적용되었다는 뜻은 아니다.

# Part IV. 위성 플랫폼과 새로운 서비스 기술

## 23. 태양전지·배터리·전력 변환의 일반 구조

~~~mermaid
flowchart LR
  S[광전 변환] --> P[전력관리 및 배전]
  P --> B[에너지 저장]
  B --> P
  P --> C[전자 장비와 컴퓨팅]
  P --> D[통신 장비]
  C --> H[열 전달]
  D --> H
  P --> Q[상태 및 전력 기록]
~~~

[N13,N16]에 따르면 태양전지, 배터리, 전력관리·배전은 우주 전자 장비의 공통 기능이다. 실제 특정 위성의 태양전지 재료, 용량, 배터리 구성은 확인된 제품 사양이 없으면 미확인으로 유지한다.

| 기술 | 의미 |
|---|---|
| Photovoltaics | 광에너지를 전기에너지로 변환 |
| Single-junction | 하나의 광흡수 접합 중심 |
| Multi-junction | 여러 흡수층으로 다양한 파장에 대응 |
| BOL/EOL | 초기 상태 및 수명 종료 시점의 특성 구분 |
| MPPT | 태양전지의 전력 이용 효율과 관련된 기능 |
| PMAD | 전력 관리 및 배전 |
| State of charge | 저장된 에너지의 상태 지표 |
| Cycle life | 정해진 조건에서 충·방전 반복에 따른 수명 |

NASA의 2026-05-07 공개 기술 개론에는 차세대 태양전지·배터리·전력전자 연구가 소개된다. 최신 연구 사례를 SpaceX 양산 제품에서 이미 입증된 기술로 취급하지 않는다. [N13,N33]

## 24. Argon 전기추진과 화학 추진의 개념 차이

SpaceX 일반 Starlink 기술 페이지는 아르곤 기반 전기추진 장비를 공개한다. [N16] ESA의 공개 원리 [N34]에 따르면 전기추진은 전력을 이용해 추진제에 에너지를 전달하며 장시간 사용에 적합한 영역이 있다.

| 구분 | 화학 추진 | 전기 추진 |
|---|---|---|
| 에너지 | 추진제의 화학 에너지 | 공급된 전기 에너지 |
| 일반 특징 | 짧은 시간에 비교적 큰 힘을 제공하는 방식 | 긴 시간에 걸쳐 적은 추진제 사용에 유리한 방식 |
| 주요 평가 | 저장·재료·화학적 환경 | 전력·전자장비·수명·열 |
| 증거 | 실제 임무와 자격 결과 | 실제 운용·열화·서비스 가용성 |

두 방식은 서로 다른 임무 및 기술 요구를 만족한다. 실제 위성 엔진의 상세 설계, 궤도 기동 계산, 운용 제어와 파라미터는 다루지 않는다.

## 25. Star tracker와 reaction wheel

Starlink의 공개 기술 페이지는 자체 별 관측 센서와 네 개의 반작용 휠을 설명한다. [N16] NASA의 공개 개론 [N35]는 별 관측과 자세 결정, 반작용 휠의 일반 물리 원리를 설명한다.

| 장치 | 물리적 의미 |
|---|---|
| Star tracker | 별 영상과 기준 정보로 자세 추정을 돕는 센서 |
| Gyroscope | 회전 상태를 관측하는 센서 |
| Reaction wheel | 내부 회전자의 각운동량 변화를 이용하는 장치 |
| Attitude | 물체의 방향·회전 상태 |
| Navigation | 위치 및 운동 상태 관련 정보 |
| Observability | 관측을 통해 내부 상태를 어느 정도 알 수 있는지 |

별 추적기는 그 자체로 모든 위치·고도 정보를 정확히 알려주는 단일 센서가 아니다. 실제 센서 융합 방법과 제어 구현·보정 알고리즘은 공개 자료로 확인되지 않는다.

## 26. Polaris Dawn과 SpaceX EVA 우주복

SpaceX의 2024-09-10~15 임무 기록 [N17]에는 약 36개의 연구와 SpaceX 신규 우주복을 사용한 상업 우주유영, Dragon에서의 Starlink 광통신 실증이 기록된다. 2024-05-04의 우주복 발표 [N18]에서는 기존 IVA 우주복에서 발전한 관절, 소재, 헬멧 HUD 및 카메라 등이 소개됐다.

| 기술 | 의미 |
|---|---|
| IVA | 우주선 내부 활동을 위한 우주복 |
| EVA | 우주선 외부 활동을 위한 우주복 |
| Mobility | 우주복 착용 중의 움직임과 사용성 |
| Visor | 시야 및 광환경 관련 부품 |
| HUD | 시야 영역에 상태 정보를 표시하는 장치 |
| Human factors | 사람과 장비가 함께 작동하는 환경의 사용성 |
| Suit qualification | 특정 우주 활동 조건에 대한 적합성 증거 |

Polaris Dawn에서 EVA가 이루어졌다는 사실은 장시간 독립 생명유지장치, 달 표면 사용 및 미래 임무의 인증까지 완료되었다는 의미가 아니다. 공개 기능 및 사건의 역사적 의미만 분석하며 감압·생명유지 절차나 장비 설정을 제공하지 않는다.

## 27. Rideshare: 여러 고객의 우주 화물을 함께 운송

2026-10-01 Transporter-18 공식 결과 [N19]는 130개의 탑재물과 4개의 궤도운송 차량에 실려 이후 별도로 배치될 41개의 탑재물이 포함됐다고 밝혔다. 전체 Rideshare 프로그램 누적 1,800개 이상의 탑재물 발사도 해당 날짜 기준으로 공표했다.

| 관측 | 수치 | 해석 |
|---|---:|---|
| Transporter-18 탑재물 | 130개 | 공개 임무 총계 |
| 이후 배치 대상 | 41개 | 전체 130개에 포함; 중복 합산 금지 |
| 부스터 비행 | 25번째 | 해당 자산의 공개 이력 |
| 전체 프로그램 | 1,800개 이상 | 2026-10-01 기준 회사 집계 |

[Rideshare의 공식 상품 설명 N36]은 소형 위성의 공동 운송을 제공한다. 실제 고객 계약 조건과 후속 임무 상태는 별도다. 이 보고서는 발사·배치 절차, 상세 장착 치수, 운용 지침 대신 고객 요구·형상·화물 식별·검증 및 인계 정보에 초점을 둔다.

## 28. Starlink V5: 소비자 RF 전자제품의 개선

제조사 비교 페이지 [N20]의 V4(Standard 4 X) 및 V5 사용자 단말 공개값.

| 항목 | V4 | V5 |
|---|---:|---:|
| 하드웨어 최대 속도 | 400+ Mbps | 375+ Mbps |
| 크기 | 594×383×39.7 mm | 384×306×34 mm |
| 안테나 단품 질량 | 2.9 kg | 1.1 kg |
| 평균 전력 범위 | 75–100 W | 35–50 W |

V5의 안테나 단품 질량 감소는 약 62.1%이며, 평균 전력 범위의 단순 중간값 비교에서는 87.5 W에서 42.5 W로 약 51.4% 감소한다. 이 중간값은 실제 평균 측정값이 아니라 공개 범위의 산술 비교다. 더 작고 효율적인 제품이 모든 상황에서 더 빠르다는 뜻이 아니며 하드웨어 최고 속도 및 실제 서비스 품질을 구분한다.

## 29. Enterprise Transit: 통신 용량과 계약상 서비스

Starlink의 공식 Transit 상품 [N21]은 여러 게이트웨이 장비를 결합해 최대 20 Gbps의 대칭 전송 서비스를 공표한다. 원격 지역, 기업, 통신사 등의 서비스 요구를 대상으로 한다.

| 비교 | 가정용 위성 인터넷 | 기업용 Transit |
|---|---|---|
| 제품 목적 | 개별 가입자 접속 | 기업·지역 네트워크 연결 |
| 용량 | 개별 상품과 지역 조건 | 계약상 용량 및 별도 설비 |
| 검증 | 단말·가입자 체감 품질 | 서비스 계약 및 실제 운영 |
| 운영 | 사용자 장비 및 외부망 | 고객 인프라·공급자 연동 |

공표 최대 용량은 실제 모든 지역·시간의 유효 처리량이 아니다. 상세 네트워크 설정, 대상 탐색 및 운영 구현은 분석하지 않는다.

## 30. 천문학과 위성 밝기, 우주 환경

SpaceX의 2020-04-28 기술 공개 [N22]는 위성의 반사광을 줄이려는 DarkSat 시도와 표면 색·열관리 사이의 상충을 설명했다. 당시 제조사가 약 55% 밝기 감소를 보고한 것은 그 실험의 조건에 관한 결과이지 2026년 전체 위성의 평균 밝기가 아니다.

ESA의 2026-09-14 공개 환경 자료 [N23]는 2025년 전 세계 300회 이상 발사와 4,000개 이상 새 탑재물, 파편 및 객체 관리 문제를 설명한다. 이 숫자는 SpaceX만의 발사·위성 수가 아니다.

| 검토 요소 | 필요한 독립 근거 |
|---|---|
| 광학 관측 영향 | 세대·관측 조건별 실제 밝기 데이터 |
| 전파 관측 영향 | 천문학 연구기관 및 관계 기관의 관측 |
| 우주 잔해 | 기관별 정의에 맞는 추적 및 환경 통계 |
| 수명 종료 | 운영 기록 및 책임 기관의 평가 |
| 제품 표면 | 재료·열·전기·광학 특성의 상충 |

고객 서비스 확대와 과학 관측 및 우주 환경의 영향을 함께 고려한다. 특정 궤도 추적·회피 알고리즘 또는 운용 절차를 제시하지 않는다.

# Part V. 검증 산출물과 재현 가능한 학습

## 31. 기술 리더의 증거 체크리스트

| 검토 주제 | 강한 근거 | 피해야 할 오류 |
|---|---|---|
| AI1 성능 | 실제 작업, 계측 환경, 서비스 품질 기록 | 전력을 FLOPS로 임의 변환 |
| Terafab | 실물 시험 칩, 공정·수율·제조 성과 | 착공을 양산으로 해석 |
| PLP | 패키지별 검사·재료·수명 자료 | 직무 요구를 모든 양산 제품 채택으로 해석 |
| Silicon reliability | 적용 조건과 시험 범위·관측·분석 | 일반 시험 개념을 실제 시험 조건으로 단정 |
| RF 필터 | 데이터시트 및 제품별 시험 | 인수 사실을 특정 제품 탑재로 해석 |
| 위성 전력 | 실제 제품의 조건별 전력·에너지 | 최대와 평균, W와 Wh 혼동 |
| 우주복 | 임무별 실증 및 적합성 | 단일 우주유영을 미래 자격 전체로 확대 |
| Rideshare | 화물·인도·후속 서비스 기록 | 포함 관계를 무시한 중복 합산 |
| 통신 | 실제 계약 조건·지역별 실측 | 최대 공표 속도를 가입자 보장 속도로 해석 |

## 32. 오프라인 계산 및 검사 실습

[spacex-nextgen-engineering-lab.mjs](spacex-nextgen-engineering-lab.mjs)에는 공개 V4/V5 단말 제원의 산술 비교, 가상 지상 전자장비의 에너지·수율, 가상 오류 기록의 입력 검사를 넣었다. 실제 우주선·위성·통신망에 접속하거나 실제 제어·운용 환경을 재현하지 않는다.

~~~bash
node spacex-nextgen-engineering-lab.mjs
~~~

표준 JavaScript(Node.js 18 이상)만 필요하다. 계산 결과와 단위 검사의 실제 실행 상태는 후속 절에 기록한다. 실제 SpaceX 장비에 대한 검증은 아니다.

### 32.1 실행 결과와 자체 검사

작성 과정의 V8 JavaScript 실행 환경에서 저장한 코드와 동일한 함수 및 데이터를 실행했다. Node.js CLI의 별도 프로세스 실행은 수행하지 않았으며, 외부 라이브러리가 없는 MJS 파일을 제공한다.

| 구분 | 계산 결과 |
|---|---:|
| 공표 V4→V5 안테나 단품 질량 감소 | 62.07% |
| V4 전력 범위 중간값 | 87.5 W |
| V5 전력 범위 중간값 | 42.5 W |
| 범위 중간값 감소 (실측 평균 아님) | 51.43% |
| 가상 지상 175 W 장비의 2시간 소비 에너지 | 0.35 kWh |
| 가상 패키지 최초 합격률 | 92% |
| 가상 패키지 최종 합격률 | 95% |
| 가상 양품당 비용 | 2 CU |
| 가상 지상 처리기 모델 상한 | 20 GFLOPS |
| 가상 오류 기록 관측 건수 | 5/6 |
| 가상 오류 기록에서 검증된 불일치 | 1건 |

위 예시는 SpaceX의 실제 수율이나 오류율이 아니다. 가상 오류 기록은 상호 배타적인 교육용 분류를 사용하며, verifiedMismatch는 독립 결과 확인에서 발견된 불일치를 뜻한다. 검출되지 않은 실제 SDC의 확률을 이 값으로 추정할 수 없다.

**자체 시험 25개 PASS / 0개 FAIL.** 수치 및 분모, 잘못된 입력, 중복 기록, 결측값, 전력 범위 및 수율 일관성을 검사했다. 실제 제품 시험, 방사선 시험 및 비행 인증을 수행한 것은 아니다.

## 33. 원문 및 증거 지도

기준일 2026-12-28. 공식 HTML 본문, 직무 설명과 연구 초록/기관 설명을 검토했다. 일부 PDF의 직접 접근이 불가능해 전문 분석이나 원본 규격 조항의 적합성 검토는 수행하지 않았다.

| ID | 출처 | 범위 |
|---|---|---|
| N01 | [SpaceX Starmind AI1](https://www.spacex.com/spacexai/starmind) | 공표 AI1 사양, Gigasat 및 계획 |
| N02 | [SpaceX Starmind Electrical Hardware](https://job-boards.greenhouse.io/spacex/jobs/8930403002) | 전기·고속 통신·전력·열 개발 업무 |
| N03 | [SpaceX Updates, 2026-08-06 Terafab 발표](https://www.spacex.com/updates/starship-2025) | 연구용 fab, Grimes County 시설 계획 |
| N04 | [Reuters 2026-10-20](https://www.reuters.com/business/media-telecom/spacex-teslas-terafab-targets-2028-volume-chip-production-musk-says-2026-10-20/) | SRAM 시험 칩·2028년 양산 목표와 불확실성 |
| N05 | [SpaceX Silicon Packaging Technician](https://job-boards.greenhouse.io/spacex/jobs/8609256002) | 패키징 내재화 관련 업무 |
| N06 | [SpaceX Sr. Silicon Packaging Process Engineer](https://job-boards.greenhouse.io/spacex/jobs/8517479002) | 제조·패키지·공정 개발 |
| N07 | [SpaceX Sr. Materials Engineer](https://job-boards.greenhouse.io/spacex/jobs/8973364002) | 태양전지·PLP·PCB 소재 업무 |
| N08 | [SpaceX Silicon Reliability Test](https://job-boards.greenhouse.io/spacex/jobs/8701462002) | 신뢰성 시험·고장 분석 |
| N09 | [SpaceX SOC/ASIC DFT](https://job-boards.greenhouse.io/spacex/jobs/8999749002) | DFT·ATE·post-silicon 관련 업무 |
| N10 | [SpaceX ASIC Design Verification](https://job-boards.greenhouse.io/spacex/jobs/8633040002) | RTL 및 검증·bring-up |
| N11 | [SEC Akoustis 자산 거래 완료 2025-05-15](https://www.sec.gov/Archives/edgar/data/1584754/000121390025044032/ea024225601ex99-1_atech.htm) | Tune Holdings의 법원 승인 자산 취득 |
| N12 | [Akoustis XBAW](https://akoustis.com/xbaw-technology/) | 제조사 RF 필터 기술 개요 |
| N13 | [NASA 2026 Small Spacecraft Power](https://www.nasa.gov/smallsat-institute/sst-soa/power-subsystems/) | 태양전지·저장·PMAD |
| N14 | [NASA 2026 Small Spacecraft Thermal](https://www.nasa.gov/smallsat-institute/sst-soa/thermal-control/) | 열 전달 및 방열 기술 개론 |
| N15 | [NASA JSC Radiation](https://www.nasa.gov/reference/jsc-radiation/) | RHA 및 방사선 영향 |
| N16 | [Starlink Technology](https://starlink.com/technology) | 일반 위성 추진·전력·센서·휠 |
| N17 | [SpaceX Polaris Dawn, 2024-09](https://www.spacex.com/launches/polarisdawn) | 실제 우주유영·광통신 연구 |
| N18 | [SpaceX Updates, EVA suit 2024-05-04](https://www.spacex.com/updates/starship-2025) | 공개 우주복 기능 |
| N19 | [SpaceX Transporter-18, 2026-10-01](https://www.spacex.com/launches/transporter18/) | 실제 화물과 부스터 이력 |
| N20 | [Starlink V4/V5 comparison](https://starlink.com/us/support/article/5465736f-fa8d-3ac1-dd3a-7a259d12fa8d) | 제품 공개 크기·전력·속도 |
| N21 | [Starlink Transit](https://starlink.com/business/transit) | 기업용 서비스 공표 용량 |
| N22 | [SpaceX Updates, 2020-04-28 Astronomy](https://www.spacex.com/updates/starship-testing-may-2026) | 역사적 밝기 저감 실험과 기술 과제 |
| N23 | [ESA 2026 Space Environment Report graphic, 2026-09-14](https://www.esa.int/media/payloads-and-objects-2026-space-environment-report) | 2025년 전 세계 발사·탑재물과 환경 |
| N24 | [SpaceX Starmind Embedded Software](https://job-boards.greenhouse.io/spacex/jobs/8871006002), [AI Satellites Software](https://job-boards.greenhouse.io/spacex/jobs/8676015002) | 지상 및 우주 개발 업무 구별 |
| N25 | [NASA GSFC Heat and Temperature](https://cosmicopia.gsfc.nasa.gov/qa_sp_ht.html) | 진공 복사 방열 개념 |
| N26 | [Google Research Project Suncatcher, 2025-11-04](https://research.google/blog/exploring-a-space-based-scalable-ai-infrastructure-system-design/) | 독립적인 경쟁 연구 방향 |
| N27 | [SpaceX public careers](https://www.spacex.com/careers/jobs/), [Silicon Assembly Production Coordinator](https://job-boards.greenhouse.io/spacex/jobs/8926839002) | PCB·silicon·solar 및 MES 업무 |
| N28 | [Fraunhofer IZM Fan-out Wafer/Panel Packaging](https://www.izm.fraunhofer.de/en/abteilungen/system_integrationinterconnectiontechnologies/arbeitsgebiete/fan-out-wafer-level-packaging.html) | 일반 패키징 원리 |
| N29 | [imec Fan-out Wafer-Level Packaging](https://www.imec-int.com/en/imec-magazine/imec-magazine-june-2019/a-new-approach-to-fan-out-wafer-level-packaging) | RDL·fan-in/out |
| N30 | [Liang et al., Journal of Manufacturing Processes, 2024](https://doi.org/10.1016/j.jmapro.2024.03.070) | FOPLP 휨 및 신뢰성 연구 공개 초록 |
| N31 | [NASA NEPP Radiation](https://nepp.nasa.gov/pages/Radiation.cfm), [NASA NESC SEE bulletin record](https://ntrs.nasa.gov/citations/20210024100) | 방사선 영향의 임무 의존성 |
| N32 | [SpaceX Starlink/Akoustis GGI·Flip-Chip](https://job-boards.greenhouse.io/spacex/jobs/8925695002) | 공개 조립 업무 |
| N33 | [NASA Small Spacecraft Technology 2026 summary](https://www.nasa.gov/smallsat-institute/sst-soa/summary/) | 2026년 4월 기준 기술 전망 |
| N34 | [ESA Electric Propulsion](https://www.esa.int/articles/what-is-electric-propulsion) | 전기추진 일반 원리 |
| N35 | [NASA 2026 GNC](https://www.nasa.gov/smallsat-institute/sst-soa/guidance-navigation-and-control/) | 센서·반작용 휠 일반 역할 |
| N36 | [SpaceX Rideshare](https://new.spacex.com/rideshare) | 상업 공동 운송 상품 |

## 34. 독립 결론

공개 정보에서 가장 중요한 새 기술 축은 **Starmind의 AI 컴퓨팅 플랫폼, Terafab의 장래 전공정 계획, Bastrop의 패키징·조립과 실리콘 신뢰성 업무, RF 필터 기술과 전력·열관리의 통합**이다. 이 분야는 반도체 소자부터 패키징·보드·제품·고객 서비스까지의 검증을 연결한다.

실제 양산 수율, 내부 회로, 특정 칩의 공정·방사선 자격, AI1의 실제 우주 연산 및 제품 비용은 확인하지 못했다. 특히 채용 공고와 설계 목표를 양산·운영 실적으로 확대하지 않는다.

[항공우주 목차](README.md) · [기존 포트폴리오](스페이스X핵심기술포트폴리오_spacex-technology-portfolio.md) · [오프라인 실습](spacex-nextgen-engineering-lab.mjs)
