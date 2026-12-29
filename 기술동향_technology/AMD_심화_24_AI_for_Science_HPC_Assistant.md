# AMD 기술 혁신 24 — AI for Science와 HPC Assistant: 과학적 발견의 속도를 바꾸는 컴퓨팅
> 조사일 2026-12-29. AMD, ORNL, DOE의 공개 발표와 일반 과학 계산 원리에 기반한 독립 기술 해설. 실제 연구의 성과와 발표된 연구 목표 및 미래 시나리오를 구분한다.

## 1. 새로운 기술의 중심은 슈퍼컴퓨터 사양이 아니라 연구 과정이다
AMD는 SC26에서 2026년 11월 16일 HPC Assistant의 공개를 발표했다. 핀란드 CSC와 협력하여 LUMI에 맞춘 기능을 개발하고 ORNL의 Frontier 지원을 추진한다고 밝혔다.[1,2] AMD의 제품 페이지 [3]에는 현재 구성된 사이트를 LUMI로 제한하고 Frontier는 추가 작업의 대상으로 이해해야 하는 상태가 나타난다. 같은 날 ORNL은 AMD 기반 Lux의 TOP500 진입을 공개했고, 12월 18일에는 AMD가 공식 개소 행사 관련 자료를 발표했다.[4,5] Lux의 시스템 성능은 앞서 분석했으므로 여기서는 연구 방법의 변화를 설명한다.

슈퍼컴퓨터가 빨라져도 연구자가 올바른 문제를 정의하고 데이터를 정리하며 적절한 계산과 실험을 연결하지 못하면 과학적 발견이 같은 속도로 늘어나지 않는다. 새로운 방향은 연산 능력에 AI를 더하는 것이 아니라 질문, 모델링, 계산, 실험, 분석의 반복을 연결하는 것이다.

## 2. 과학에서 일반 AI와 다른 문제: 진실의 기준
일반 언어 모델은 텍스트와 데이터의 패턴을 학습한다. 과학적 모델은 측정값, 수학적 관계, 물리 법칙 및 실제 재현성의 제약을 받는다. 문법적으로 설득력 있는 설명이 올바른 물리적 예측이라는 뜻은 아니다. 신소재의 후보가 이론상 좋더라도 합성 가능성과 구조적 안정성, 수명 및 가격을 만족해야 한다.
전통적인 수치 시뮬레이션은 지배방정식과 경계조건을 정의하고 이산화하여 해를 구한다. AI surrogate는 입력과 해 또는 물리량의 관계를 학습해 특정 영역에서 기존 solver의 비용을 줄이는 방향이다. 기존 solver를 완전히 없애기보다 후보를 대량 선별하고 중요한 후보를 고정밀 계산 또는 실험으로 확인하는 분업이 가능하다.

~~~mermaid
flowchart TD
 Q["Scientific question / constraints"] --> D["Curated observations and simulation data"]
 D --> M["Physics-based solver and learned models"]
 M --> P["Candidate / predicted property + uncertainty"]
 P --> X["High-fidelity simulation or controlled experiment"]
 X --> A["Analysis, comparison and scientific judgment"]
 A --> D
 A --> Q
~~~

이 closed loop에서 새로운 데이터가 모델의 불확실성을 줄일 수 있다. 그러나 잘못된 label이나 measurement artifact가 반복적으로 feedback에 들어가면 오류가 강화될 수도 있다. 인간 연구자의 가설과 domain knowledge, 물리적 검증이 필요하다.

### 2.1 계산 시간과 발견 시간은 다르다
가상의 신소재 연구에서 후보 10만 개를 고정밀 simulation 한 개당 10분으로 평가하면 총 약 100만 분의 계산량이 든다. AI로 선별하여 1,000개만 동일 simulation으로 확인할 수 있다면 해당 고정밀 계산량은 100분의 1로 감소한다. 단, 모델 학습과 후보 선별 비용을 제외한 이상적 예시이며 중요한 후보를 놓치지 않는다는 가정도 들어 있다. 실제 결과는 false-negative rate, exploration strategy, 실험실의 처리 속도와 비용에 따라 달라진다.
물리 실험이 느리거나 고품질 데이터를 얻기 어렵다면 GPU를 늘려도 전체 연구 속도가 같은 비율로 빨라지지 않는다. 기술 리더는 end-to-end time-to-discovery와 신뢰성, 연구 비용을 함께 본다.

## 3. HPC Assistant의 구조와 역할
AMD 공개 자료에 따르면 HPC Assistant는 general-purpose agent에 HPC 시설별 문서와 작업 제출·스토리지·성능 관련 정보를 결합하는 형태다. LUMI의 지식베이스를 사용한 사례와 job-level energy 정보, profiling 및 scientific AI agent의 preview가 소개된다.[1–3] 실제 facility의 보안 정책과 계정 권한이 우선이며 prompt 수준의 지침은 강제 보안 경계가 아니다. 문서의 snapshot도 시간이 지나면 오래될 수 있다.

~~~mermaid
flowchart LR
 R["Researcher: scientific intent"] --> A["HPC Assistant"]
 K["Approved facility knowledge"] --> A
 A --> J["Resource and workflow coordination"]
 J --> H["HPC CPU/GPU job"]
 H --> O["Scientific output / performance / energy"]
 O --> R
~~~

HPC에서는 노드 수, 메모리, accelerator, MPI 및 file systems, batch scheduler, software environment가 프로젝트마다 다르다. 연구자가 계산 자체에 앞서 HPC 전문가 수준의 운영 지식을 습득해야 하는 경우 진입 비용이 높다. Assistant의 역할은 적절한 resource와 도구를 이해할 수 있도록 돕고 연구자가 계산 결과를 해석하는 데 시간을 쓰게 하는 것이다. 자동화된 작업 제출과 비용 발생, 데이터 이동은 시설의 승인과 자원 관리 정책에 맞아야 한다. 시스템 접근 권한, scheduler 제한, 비용 quota를 우회하는 기능이 아니다.

| 기존 HPC 이용의 장벽 | 기술이 줄일 수 있는 부담 | 남는 책임 |
|---|---|---|
| 복잡한 시스템별 문서 | 실제 시설 정보의 탐색 | 정보 최신성 및 정확성 |
| software/driver 차이 | 적합한 환경과 dependency 안내 | 공식 지원 조합 |
| job resource 할당 | 작업 종류에 맞는 계획 | 연구 비용과 정책 승인 |
| 성능 병목 | profiling 결과의 이해 | 인과관계 판단 |
| 에너지 사용의 불투명성 | job-level metric의 가시성 | 측정 범위와 비교 조건 |
| 여러 연구 도구의 연결 | 공통 workflow | 과학적 검증과 해석 |

## 4. AI와 HPC의 분업: 어떤 계산에 어떤 엔진이 적합한가
| 엔진/기술 | 과학에서의 역할 | 한계 |
|---|---|---|
| CPU | solver의 제어 흐름, sparse/irregular 연산, orchestration | massive parallel throughput |
| GPU | 대형 행렬, 병렬 simulation, neural model | HBM/통신 비용, precision |
| FPGA | 일부 센서 처리, deterministic data path | 전문 구현 비용 |
| 고정밀 물리 solver | 신뢰도 높은 물리 모델과 수렴 분석 | 계산량, approximation 자체의 한계 |
| AI surrogate | 후보의 빠른 예측·탐색 | 데이터 외삽, 불확실도 |
| AI agent | 지식·도구·작업 흐름의 연결 | 판단 오류, 권한 및 출처 |
| 실험 장비 | 실제 물성·반응·현상의 관측 | 비용, time, measurement uncertainty |

AI는 FP16/FP8 등으로 계산할 수 있는 workload가 많지만, 과학 수치 계산은 FP64, conservation law, numerical stability 및 residual requirement가 중요할 수 있다. 낮은 precision으로 계산을 가속하고 고정밀 refinement를 적용할 수도 있으나 문제의 conditioning과 허용오차에 따라 달라진다. AI infrastructure의 TOPS를 과학적으로 유용한 계산량과 동일시하지 않는다.

## 5. 실제 연구 프로그램과 인류의 문제
DOE Genesis Mission과 ORNL은 2026년 여러 연구 프로그램을 발표했다.[5–9] 이들은 AMD 하드웨어가 제공하는 연구 인프라의 응용 분야를 이해하는 근거다. 아래 모든 연구가 Lux에서 직접 수행됐다고 주장하지 않는다.

### 5.1 신소재와 첨단 제조
Pipit 프로젝트 [6]는 재료 및 제조 기업을 위한 foundation model 생산 체계를 연구하는 프로그램이다. 재료의 composition, crystal/microstructure, 제조 공정, 실제 strength 및 thermal behavior가 연결되어야 한다. 예를 들어 적층제조의 부품은 geometry만 같아도 공정과 냉각 과정에서 내부 microstructure가 달라져 피로 수명이나 강도가 달라질 수 있다.
ML이 simulation 및 실험 data를 학습하면 목표 특성에 맞는 후보를 빠르게 제안할 수 있다. 그 결과 제조 낭비 감소, 새로운 재료의 탐색, energy-efficient materials의 설계 가능성이 확대된다. 실제 산업적 사용에는 품질 기준, 공정 scale-up, 재료 안전성과 장기 수명, 가격이 필요하다.

### 5.2 촉매·에너지 저장
DOE의 materials initiative [7]는 예측과 실험을 연결하는 physics-aware AI를 방향으로 제시한다. 전기화학적 소재는 이온 이동, 안정성, 전자구조 및 온도·수명 특성에 영향을 받는다. 계산을 통해 더 유망한 후보를 선택할 수 있다면 배터리와 연료전지의 연구 효율이 높아질 수 있다. 이는 상용 배터리 에너지 밀도 또는 가격 개선이 이미 달성됐다는 뜻이 아니다.

### 5.3 중요 광물과 순환경제
DOE의 공개 프로그램 [8]은 중요 광물 회수 과정에서 선택적 분리의 효율을 높이려는 연구를 소개한다. 일부 금속 원소는 화학적으로 유사하여 분리가 어렵고 환경 부담이 클 수 있다. AI가 유망한 후보나 처리 조건을 찾는 데 도움을 주면 새로운 자원 회수 경로를 연구할 수 있다. 실제 환경적 이득은 시약, 에너지, 폐기물, 순도, 처리량 및 전체 공정 비용에 따라 달라진다. 이 글은 구체적인 합성 또는 분리 실험 절차를 다루지 않는다.

### 5.4 기후와 자연재해
HPC는 atmosphere/ocean의 물리적 변화, 대규모 ensemble 및 복잡한 interaction을 계산하는 기반이다. AI surrogate는 빠른 예측과 고해상도 downscaling, uncertainty estimation의 보조 수단이 될 수 있다. 극한 기상은 드문 training examples와 distribution shift의 영향을 받으므로 예측 모델의 평균 오류만으로 재난 대응의 신뢰도를 평가할 수 없다. 정확성과 조기 경보의 접근성을 개선하면 사회적 재해 비용을 낮출 가능성이 있다. 실제 정책은 관측 인프라와 예보 전달 및 대응 체계까지 포함해야 한다.

### 5.5 생명과학
HPC Assistant 발표에는 LUMI의 OpenFold3 AIM을 통한 단백질 구조 예측 workflow가 preview 사례로 소개된다.[1] 단백질 구조 예측은 후보의 공간적 구조를 이해하는 연구 보조 수단이다. 구조가 맞더라도 생물학적 기능, 분자의 안정성, 독성 및 임상적 효과가 자동으로 확정되는 것은 아니다. 치료제 연구의 시간과 비용을 일부 줄일 가능성은 있으나 실험·임상 평가와 규제가 필요하다.

## 6. 사회적 변화: 계산 자원 접근성과 연구의 책임
과학 연구에서 AI가 반복 작업을 줄이면 적은 인력의 연구팀이 더 많은 가설을 살펴볼 수 있다. 지역 대학과 작은 연구실에 공공 HPC 접근성이 확대된다면 연구 역량의 분산과 협력이 촉진될 수 있다. 반면 대형 계산 자원과 데이터가 소수 기관에 집중되면 격차가 커질 수 있다. 공개 software와 공개 dataset은 중요한 기반이지만 연구자 자격, 자원 배분, 전력, 유지비, 학습 기회와 국제적 접근의 문제도 남는다.
과학적 결과가 자동화된 pipeline을 거치면서 출처가 불명확해지거나 불확실성이 삭제되면 잘못된 결론이 대규모로 재생산될 수 있다. 데이터·모델·물리 solver의 version과 provenance, 독립적 재현, 논문 검토 및 실험적 확인은 지속적으로 중요하다.

## 7. 엔지니어링 리더의 전망
AMD의 과학 컴퓨팅 혁신은 하나의 연구용 GPU를 판매하는 것 이상으로 CPU·GPU·NIC·runtime·사용자 인터페이스를 연결해 과학적 작업의 마찰을 줄이는 방향이다. 장기적으로 중요한 지표는 단순 계산 성능이 아니라 하나의 과학적 질문에 대해 신뢰할 만한 답을 얻는 데 필요한 시간과 비용, 에너지, 연구자가 실제로 얻은 지식이다. AI가 과학자의 책임을 대체한다는 전망보다는 더 많은 연구자가 반복적 계산의 장벽을 넘어 실제 자연을 이해하는 데 집중할 수 있게 하는 도구로 보는 것이 타당하다.

## 공개 자료
1. [AMD HPC Assistant, 2026-11-16](https://www.amd.com/en/blogs/2026/amd-brings-agentic-ai-to-supercomputing-with-open-source-amd-hpc.html)
2. [AMD SC26 scientific computing announcement](https://newsroom.amd.com/news/sc26-amd-expands-frontier-scientific-computing/)
3. [AMD HPC Assistant product and current-version limitations](https://www.amd.com/en/solutions/high-performance-computing/hpc-assistant.html)
4. [ORNL Lux system debut, 2026-11-16](https://www.olcf.ornl.gov/2026/11/16/lux-genesis-mission/)
5. [AMD Lux press kit, 2026-12-18](https://newsroom.amd.com/press-kits/amd-supports-lux-supercomputer-genesis-mission/)
6. [ORNL — Pipit materials and manufacturing project](https://www.ornl.gov/project/ai-accelerated-materials-development-and-advanced-manufacturing-applications)
7. [DOE — Designing materials with predictable functionality](https://www.energy.gov/undersecretaryforscience/genesis-mission/designing-materials-predictable-functionality)
8. [DOE — Securing critical minerals supply](https://www.energy.gov/undersecretaryforscience/genesis-mission/securing-americas-critical-minerals-supply)
9. [ORNL Genesis Mission Phase II projects, 2026-10-08](https://www.ornl.gov/news/ornl-selected-for-six-phase-ii-genesis-mission-awards/)
