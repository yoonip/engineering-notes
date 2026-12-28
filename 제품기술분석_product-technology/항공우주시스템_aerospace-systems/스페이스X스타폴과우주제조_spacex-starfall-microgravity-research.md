# SpaceX Starfall, 민간 유인 비행과 우주 제조 — 독립 기술 리더 리뷰
## Starfall / COSMOS / Free-flyer / Commercial LEO / Space medicine / Optical materials / Research metrology

조사 기준: **2026-12-28 KST**. 기존 네 개의 SpaceX 기술 리뷰에서 다루지 않았거나 부분적으로 다룬 별도 제품 Starfall과 관련 연구 생태계를 확장한다. 제조사·정부기관·고객의 발표와 동료심사 논문의 증거를 구분한다. SpaceX 직원의 내부 기술 판단, 비공개 설계, 실제 장비 검증 또는 생물학적 실험을 수행한 기록이 아니다.

- 기존 자료: [Starship 완전 재사용](스타십V3완전재사용기술리뷰_starship-v3-flight16-engineering-review.md) · [핵심 기술 포트폴리오](스페이스X핵심기술포트폴리오_spacex-technology-portfolio.md) · [Starmind와 반도체](스페이스X차세대컴퓨팅과반도체제조_spacex-starmind-silicon-space-systems.md) · [산업용 통신과 우주 인프라](스페이스X지상통신과우주인프라_spacex-industrial-connectivity-and-space-infrastructure.md).
- [독립 오프라인 연구 데이터 검증 코드](spacex-research-evidence-lab.mjs).
- F: 공개 사건 / M: 제조사 공표 제원 / T: 계획·목표 / R: 발표된 연구 결과 / A: 독립 분석 / H: 가상 교육 예제 / U: 미확인.
- 범위: 민간 과학·운송·상용 제조 및 공학적 증거 관리. 실제 우주선의 제어·운용·상세 재진입 구현, 의료·생물학 실험 절차, 비공개 고객 자료는 다루지 않는다.

## 0. Executive review: 새로운 사업의 핵심은 우주에서 만든 결과물의 품질이다

| 기술 축 | 2026-12-28 현재 공개 근거 | 다음 증거 |
|---|---|---|
| Starfall | 2026년 6월 첫 시험 발사, 10월 두 번째 발사 [S01–S03] | 실제 반환된 민간 연구품, 반복 운영 및 비용 |
| BentoBox | 1톤급 연구·제조 플랫폼의 2028년 이후 임무 계약 발표 [S04,S05] | 통합·시험·서비스의 완료 |
| COSMOS | ARPA-H의 12월 10일 연구 및 우주 서비스 사업자 선정 [S06–S08] | 실제 임무, 비교 연구 및 결과 |
| Varda | 특정 의약품 결정 형태의 우주 제조·반환 연구 논문 [S09] | 반복 생산·제품별 이점·경제성 |
| ZBLAN 광섬유 | NASA의 2024년 장거리 섬유 생산 실적 [S10,S11] | 제품별 손실 특성과 양산 품질 |
| Inspiration4 | 실제 민간 비행, 2024년 다중오믹스 연구 [S12,S13] | 더 큰 독립 표본과 장기 재현성 |
| Fram2 | 2025년 우주 의료 영상의 실증 [S14,S15] | 영상 정확성 및 임무별 의료 사용 적합성 |
| 민간 정거장 | Axiom·Vast 개발 및 NASA의 후속 프로그램 [S16–S22] | 실물 검증·인증 및 실제 서비스 |

**[A] 결론:** 발사 성공은 고객 연구의 시작에 불과하다. 실험 시료, 환경 기록, 데이터 및 반환한 제품의 품질을 검증해야 고객에게 가치가 전달된다. Starfall 사업의 성과도 발사 횟수 하나로 평가할 수 없다.

~~~mermaid
flowchart LR
    A[연구자와 고객] --> B[실험 장비 및 시료]
    B --> C[SpaceX 운송 서비스]
    C --> D[우주 연구 플랫폼]
    D --> E[환경·과학·품질 기록]
    D --> F[연구품 반환]
    E --> G[독립 지상 분석]
    F --> G
    G --> H[재현성 및 고객 가치]
~~~

그림은 공개 사업의 기능적 경계다. SpaceX의 내부 시스템 설계나 운항 절차가 아니다.

# Part I. Starfall과 독립형 우주 연구 플랫폼

## 1. Starfall이라는 제품을 별도로 보는 이유

SpaceX 홈페이지의 차량 목록에는 Starfall이 별도 항목으로 등장한다 [S00]. 다만 조사 환경에서 공식 차량 상세 페이지를 직접 열 수 없어 모든 공표 제원을 원문으로 확인하지 못했다. 제품의 상세 사양을 외부 기사만으로 확정하는 대신 두 시험 비행, 민간 고객 계약 및 정부 연구 사업의 확인 가능한 기록을 분석한다.

| 제품 | 기능적 역할 | 사람이 직접 연구하는가? |
|---|---|---|
| Falcon 9 | 우주로의 발사 서비스 | 차량 자체는 연구실이 아님 |
| Starship | 대형 우주 운송 플랫폼 | 임무 및 개발 형상에 따라 다름 |
| Crew Dragon | 승무원 운송 및 일부 자유 비행 연구 | 가능 |
| Cargo Dragon | ISS 등 고객 화물 운송·반환 | 승무원은 타지 않음 |
| Starfall | 무인 실험·제조 물품의 반환을 위한 신규 플랫폼 | 자율 연구 장비를 수용하는 방향 |
| BentoBox | 고객 실험 및 제조 장비의 모듈형 호스팅 | Space Cargo의 제품 |

SpaceX와 Space Cargo는 동일한 회사가 아니다. Starfall과 BentoBox도 하나의 동일한 제품명이 아니다. 상업 계약의 경계를 구분해야 한다.

## 2. Starfall의 비행 및 계약 연표

| 날짜 (현지 사건/발표) | 사실 또는 계획 | 확인 수준 |
|---|---|---|
| 2026-06-23 | Falcon 9을 이용한 첫 시험 비행, 분리 확인 | F, 전문 매체가 회사 발표를 확인 [S01] |
| 2026-09-15 | Space Cargo Unlimited의 1톤급 BentoBox 계약 발표 | F(계약), T(실제 비행) [S04,S05] |
| 2026-10-20 | Bandwagon-5 탑재물 32개에 Starfall 포함, 두 번째 시험 발사 | F, 제조사 및 전문 매체 [S02,S03] |
| 2026-12-10 | ARPA-H COSMOS의 우주 운송·비행 서비스 제공자로 SpaceX 선정 | F(선정), T(향후 임무) [S06,S07] |
| 2028년 이후 | BentoBox 임무 | T, 고객 발표 및 룩셈부르크 기관 설명 [S04,S05] |
| 2028년 말 | COSMOS의 첫 Starfall 임무 계획 | T, 미국 기관 발표 [S07] |

주의: 첫 발사 이후 기체 분리를 확인했다는 기록을 전체 임무 완전 성공 또는 같은 기체의 반복 재사용 증거로 바꾸지 않는다. Bandwagon-5 공식 페이지의 사전 이벤트 표를 실측 궤적이나 실제 완료 시간으로 사용하지 않는다. 이 조사에서 민간 연구품의 반환 및 실제 고객 품질을 확인할 완전한 임무 보고서는 확보하지 못했다.

## 3. Dedicated free-flyer와 ISS 호스팅의 차이

Free-flyer는 다른 정거장의 일부가 아니라 독립적인 우주 플랫폼으로 연구 환경을 제공하는 제품 범주다. ISS의 유인 실험 시설과 달리 별도의 자산과 서비스 수명주기를 갖는다.

| 평가 항목 | 유인 정거장 호스팅 | 독립 무인 연구 플랫폼 |
|---|---|---|
| 연구 접근 | 승무원의 관측·지원 가능 | 원격 및 자율 장비 의존 |
| 인프라 | 공유 연구실·전력·데이터 및 기타 서비스 | 플랫폼 자체 또는 통합 모듈의 지원 |
| 장비 운용 | 여러 연구자·임무 간 공동 이용 | 제품 및 고객별 자동화 |
| 연구 기간 | 정거장의 연속 운영과 수송 일정에 영향 | 해당 개별 임무의 기간 |
| 샘플 반환 | 별도 화물 수송 서비스에 의존 | 반환 가능한 플랫폼에서 통합 가능 |
| 경제성 | 공동 설비·자원 배분 | 임무당 비용과 유효 연구품 품질 |
| 위험 | 승무원 보호 및 공동 시스템에 대한 영향 | 자율 장비·관측 및 결과 확보 |

선택 기준은 고객의 연구 요구와 책임기관, 실제 공급자가 입증한 서비스를 함께 고려하는 것이다. 자유 비행이 모든 실험에 더 유리한 것은 아니다.

## 4. BentoBox: 고객 연구 장비의 표준화

Space Cargo Unlimited와 룩셈부르크 우주기관의 자료 [S04,S05,S23]는 다양한 고객 연구를 하나의 모듈에 통합하는 방향을 보여 준다. 2028년 이전에는 해당 Starfall 계약에 따른 실제 비행을 완료한 실적으로 해석하지 않는다.

Space Cargo 고객 발표는 기존 100 kg급 미션에서 1,000 kg급으로의 확대를 제시한다. 두 수치가 동일한 고객 실물 생산량의 정의인지 확인되지 않으므로 10배는 계약에 소개된 호스팅 질량의 단순 비율이며 실제 양품 생산량의 비율이 아니다.

~~~mermaid
flowchart TB
    A[서로 다른 고객 실험] --> B[표준 모듈 인터페이스]
    B --> C[연구 호스팅 제품]
    D[공통 자원 및 품질 요구] --> C
    C --> E[우주 플랫폼 서비스]
    E --> F[시료와 연구 데이터]
    F --> G[고객별 결과 평가]
~~~

| 제품화 관점 | 필요한 증거 |
|---|---|
| 공통 인터페이스 | 고객 장비별 적용 가능한 형상과 데이터 정의 |
| 다중 고객 | 각 실험의 책임·자원 배분 및 데이터 분리 |
| 변경관리 | 특정 고객 변경이 공유 자원에 미치는 영향의 평가 |
| 품질 | 실제 반환품의 고객 요구 충족 여부 |
| 생산 | 자격을 갖춘 장비의 반복 제조 기록 |
| 서비스 | 예약·수송·실험·반환 및 결과물 인수의 책임 구분 |

## 5. 대량화와 Scale-up의 개념

[A] 연구 규모가 커진다고 유효한 연구 결과의 수가 동일한 비율로 증가하는 것은 아니다.

- Scale-out: 동일 또는 유사한 실험 단위의 개수 확대.
- Scale-up: 실험 장비 또는 생산 규모 자체를 확대.
- Yield: 정해진 평가에 적합한 결과물의 비율.
- Batch consistency: 생산 로트 간 품질의 일관성.
- Throughput: 정의한 기간에 완료된 유효 산출물의 수.
- Traceability: 각 제품 또는 시료와 제조·관측·검사 기록의 연결.

[H] 일반 지상 제조 예제로 100개의 시험 재료 중 95개를 반환하고 그중 80개가 고객의 사전 정의된 평가에 적합하다고 가정하면 반환율은 95%, 반환된 자료 중 합격률은 80/95≈84.21%, 초기 투입 대비 적합률은 80%이다. 세 지표의 분모가 다르다. 실제 Starfall 수송이나 제조 실적이 아니다.

# Part II. 2026년 12월 ARPA-H COSMOS와 자율 연구 서비스

## 6. COSMOS는 어떤 사업인가?

ARPA-H가 2026년 12월 10일 발표한 COSMOS(Comprehensive Organ System Modeling in Outer Space)는 저궤도 환경에서 조직의 노화가 더 빠르게 진행되는지 검증하려는 연구 사업이다. [S06–S08,S24]

| 공식 발표 항목 | 의미 |
|---|---|
| 연구 분야 | 심장·뇌·신장·자궁 조직 |
| 사업 기간 | 4년 계획 |
| 전체 기관 지원 | 최대 2억 달러 |
| SpaceX 관련 선정 | 발사 및 비행 서비스, 최대 5,000만 달러 |
| Space Tango 관련 선정 | 자율 실험 플랫폼, 최대 4,270만 달러 |
| 1단계 우주 임무 | 2회 계획 |
| 첫 임무 | 2028년 말 목표 |
| 1단계 개별 연구 임무 | 약 4주간 우주 연구 및 비교 지상 실험 계획 |

지원 상한은 전체 사업비 집행 완료액 또는 SpaceX의 현재 인식 매출과 같지 않다. 1단계가 실제로 연구 가설을 지지하는지에 따라 후속 활용 여부가 달라진다.

## 7. 역할 분리: 발사 사업자, 연구 장비, 연구기관

~~~mermaid
flowchart TD
    A[ARPA-H 연구 목표 및 사업 관리] --> X[SpaceX 운송·비행 서비스]
    A --> H[Space Tango 자율 실험 플랫폼]
    A --> R[별도 과학 연구팀]
    X --> S[Starfall 연구 환경]
    H --> S
    R --> S
    H --> E[비교 지상 연구]
    R --> E
    S --> D[우주 연구 결과]
    E --> C[지상 비교 결과]
    D --> V[독립적 과학 분석]
    C --> V
~~~

SpaceX의 역할은 차량과 수송 및 비행 서비스이며, 모든 생물학 연구나 실험 장비를 SpaceX가 직접 개발한다는 의미가 아니다. Space Tango의 SALSA 플랫폼은 연구 환경과 실험을 지원하는 별도의 개발품이다 [S08]. 역할, 하위 계약 및 장비의 실제 성숙도를 섞지 않는다.

## 8. Organ-on-Chip과 Organoid의 일반적인 차이

| 개념 | 정의 및 연구 목적 |
|---|---|
| Organoid | 생체 조직의 일부 3차원 구조와 기능을 모사하는 연구용 세포 모델 |
| Organ-on-chip | 미세유체·재료·계측 기술을 이용해 조직의 특정 환경을 모사하는 연구 장치 |
| Tissue interface | 서로 다른 조직이나 세포 환경이 만나는 영역 |
| Biomarker | 특정 생물학적 상태나 변화를 관측하기 위한 지표 |
| Functional endpoint | 조직 모델의 기능 변화와 관계된 평가 결과 |
| Ground control | 지상에서 비교되는 조건 또는 기준 |
| Translational research | 기초 결과와 실제 사람에게 적용하는 의료 근거 사이의 연결 연구 |

조직 모형은 완전한 인간 장기와 동일하지 않다. 모델에서 관측된 노화 지표 변화가 실제 사람의 노화 속도나 치료 효과로 자동 환산되지 않는다. COSMOS 발표는 연구 가설과 프로그램의 목표이지 이미 입증된 질병 치료법이 아니다. 이 글은 모델의 공학적 관계와 증거의 해석을 다루며 구체적인 생물학적 실험 방법을 제공하지 않는다.

## 9. Twinned study: 비교 연구의 논리

연구 플랫폼을 지상과 우주에서 각각 사용하고 결과를 비교하는 것은 연구 조건 차이를 명확히 하는 방법이다. [S06] 이러한 쌍 비교가 어떤 차이를 실제로 제거하는지는 연구 설계와 측정 결과에 따라 달라진다.

~~~mermaid
flowchart LR
    A[연구 질문 및 동일한 측정 정의] --> B[우주 환경에서 관측]
    A --> C[지상 환경에서 관측]
    B --> D[독립 품질 확인]
    C --> D
    D --> E[비교 가능성 평가]
    E --> F[효과 추정과 불확실성]
    F --> G[제한 사항·후속 연구]
~~~

| 교란 가능성 | 결과 해석의 질문 |
|---|---|
| 장비 개체 차이 | 두 시스템의 측정 차이가 환경 효과로 해석되고 있지 않은가? |
| 시료·로트 차이 | 같은 모집단에 관한 비교인가? |
| 우주 환경의 복합 영향 | 관측된 차이를 미세중력 하나로 유일하게 설명할 수 있는가? |
| 관측 중단 | 결측이 특정 조건에 더 많이 발생했는가? |
| 분석 버전 | 동일한 분석 정의와 소프트웨어인가? |
| 반복 및 독립성 | 센서 읽기 수와 독립 실험 단위 수가 구분되었는가? |

자율 연구 장비를 쌍으로 만들더라도 모든 물리·생물학적 변수가 완전히 동일하다고 가정하지 않는다. 발사·우주 환경·반환 과정은 연구 조건의 일부이다.

## 10. 자율 실험 장비의 시스템 인터페이스

~~~mermaid
flowchart TB
    Q[연구 요구 및 검증 정의] --> I[연구 장비와 환경 서비스의 인터페이스]
    I --> S[장비 상태 관측]
    I --> M[과학 측정]
    S --> R[기록 및 데이터 품질]
    M --> R
    R --> A[사후 분석]
    A --> V[연구 요구에 대한 증거]
~~~

| 인터페이스 범주 | 검토 문서 |
|---|---|
| 기계 및 제품 형상 | 승인된 구성의 식별과 적합성 자료 |
| 전력 및 열 | 장비의 요구 및 환경 검증 증거 |
| 데이터 | 데이터 형식, 단위, 버전, 시간 정보 |
| 환경 | 연구 결과 해석에 필요한 관측 조건 |
| 책임 | 플랫폼과 연구자의 데이터·시험·결과 책임 |
| 변경 | 이전 결과의 적용 가능성 및 개정 기록 |

실제 SALSA나 Starfall의 하드웨어 제어 및 센서 설정은 공개 자료에서 확인하지 못했다. 위 표는 일반적인 제품 인터페이스 검토 틀이다.

# Part III. 미세중력 제조와 재료·광학 분야

## 11. Microgravity: 중력이 사라진 것이 아니다

NASA의 교육 자료 [S25,S26]에 따르면 저궤도에서 지구 중력은 여전히 작용한다. 우주선과 내부 물체가 함께 자유낙하하는 운동 때문에 겉보기 무게가 작아진다. 실제 환경에는 다양한 작은 교란이 있을 수 있다.

| 지상에서 중요한 현상 | 작은 유효 가속도에서의 변화 |
|---|---|
| Sedimentation | 밀도 차이로 인한 침강 영향이 작아질 수 있다. |
| Buoyancy | 밀도 차이로 인한 부력 영향이 작아질 수 있다. |
| Natural convection | 부력에 의존하는 자연 대류의 영향이 줄어들 수 있다. |
| Diffusion | 분자·물질의 확산이 상대적으로 중요해진다. |
| Surface tension | 액체 계면과 젖음의 영향이 상대적으로 중요해진다. |
| Capillarity | 작은 구조에서의 모세관 현상이 중요해질 수 있다. |

모든 유체 운동이 사라지는 것은 아니며 모든 결정·재료의 품질이 우주에서 자동으로 개선되는 것도 아니다.

## 12. 지상 실험과 우주 연구의 보완 관계

| 환경 | 장점 | 한계 |
|---|---|---|
| 일반 지상 실험 | 비용, 접근성, 반복 및 계측 | 장기간 미세중력 환경 제공 불가 |
| Drop tower | 짧은 자유낙하 연구 | 실험 시간 제한 |
| Parabolic flight | 사람과 장비의 단기 미세중력 관측 | 짧고 반복되는 조건 |
| ISS | 지속적인 미세중력 및 연구 시설 | 임무·공유 설비·수송 제약 |
| 독립 무인 플랫폼 | 임무별 연구 서비스와 반환 통합 가능성 | 실제 플랫폼 가용성 및 검증 필요 |

NASA Glenn Zero Gravity Research Facility의 공표 미세중력 지속시간은 약 5.18초다 [S27]. 이것은 지상 실험 장비의 사례이며 Starfall과 직접 동일한 환경이나 임무를 뜻하지 않는다. 장기간 필요한 물질 변화는 시간 규모가 다른 시험 결과를 별도로 평가해야 한다.

## 13. 결정의 구조와 Polymorphism

같은 화학적 성분도 고체에서 다른 결정 배열을 가질 수 있다. 이를 polymorphism(다형성)이라 한다. 결정의 배열은 용해 특성이나 안정성 등 여러 물성을 변화시킬 수 있다.

| 분석 용어 | 의미 |
|---|---|
| Nucleation | 새로운 결정상의 형성과 관계된 현상 |
| Crystal growth | 결정 구조의 성장 |
| Polymorph | 동일한 화학 성분의 서로 다른 결정 구조 |
| Metastability | 일정 조건에서 유지될 수 있는 준안정 상태 |
| Amorphous | 장거리 규칙 구조가 없는 상태 |
| XRPD | X선 회절을 이용한 결정 구조 분석 |
| DSC | 열적 사건과 열 흐름을 분석하는 계측 |
| Spectroscopy | 물질과 전자기 복사의 상호작용을 분석 |

여기서는 결정·재료의 일반 개념과 분석 결과의 해석을 설명한다. 실제 의약품 제조 방법이나 치료용 조성의 개발 절차를 제시하지 않는다.

## 14. Varda W-1: 실제 동료심사 논문의 증거

2026-04-08 npj Microgravity에 Bauser 등의 연구가 게재되었다 [S09]. 연구는 지상 기준 시료와 비교하여 Varda가 우주에서 형성한 특정 ritonavir 결정 형태와 함께 반환한 비교 시료의 안정성을 평가했다.

| 구분 | 확인한 사실 |
|---|---|
| 발사 | 2023-06-12 SpaceX Falcon 9 / Transporter-8 |
| 연구 장비 및 반환 캡슐 | Varda Space Industries |
| 위성 버스 | Rocket Lab의 Pioneer |
| 반환 | 2024-02-21 |
| 논문 공개 | 2026-04-08 npj Microgravity |
| 연구 결과 | 특정 준안정 결정 형태의 반환과 연구 조건에서의 안정성 보고 |
| 근거의 한계 | 모든 의약품의 우주 생산 우월성이나 임상적 효능을 검증한 연구가 아님 |

이 사례는 SpaceX가 발사 서비스를 제공한 고객 연구이며 Starfall의 자체 연구 또는 같은 제품의 검증이 아니다. 2024년 사전 공개 논문과 2026년 동료심사 논문을 구분해 인용한다. [S09,S28]

## 15. 제조 수율과 결정 품질 평가의 관계

| 지표 | 필요한 해석 |
|---|---|
| 제품 질량 | 유효 제품과 부산물·폐기품을 구분 |
| Phase identity | 원하는 재료 상태인지 확인 |
| Purity | 측정 정의 및 기준 자료 |
| Particle characteristics | 분포·형상과 분석 조건 |
| Stability | 정해진 환경과 관측 기간에 관한 증거 |
| Reproducibility | 독립적인 제조 단위 간 일관성 |
| Yield | 시작 또는 반환한 물질 중 평가에 적합한 비율 |

시험 시료에서 원하는 상태가 관측되었다고 대량 생산품 전체가 같은 상태라고 판단할 수 없다. 제조의 경제성은 유효 적합품의 수와 품질, 검사·수송·재작업 비용을 모두 고려해야 한다.

## 16. ZBLAN: 광섬유 재료의 우주 제조

ZBLAN은 불화물 계열 유리 소재이다. ISS National Lab의 2024-02-14 발표는 Flawless Photonics의 실험 장비가 Falcon 9으로 발사된 Northrop Grumman NG-20 보급 임무를 통해 ISS에 전달되었다고 설명한다. [S11]

NASA의 2024년 성과 리뷰는 2024년 2~3월 Flawless Space Fibers-1 장비로 **7마일 이상(약 11.3 km 이상)** 광섬유가 생산되었다고 보고했다 [S10]. 단일 연속 생산 길이와 누적 생산 길이는 구별한다. 제조된 모든 섬유의 상용 통신 손실이나 품질이 같은 것은 아니다.

| 검토 기술 | 공학적 의미 |
|---|---|
| Glass formation | 재료가 유리 상태를 형성하는 특성 |
| Crystallization defect | 유리 중 원하지 않는 결정상 등의 형성 |
| Optical attenuation | 광 신호 전달 중 감소하는 정도 |
| Fiber uniformity | 섬유의 물리적·광학적 일관성 |
| Mechanical reliability | 실제 사용 환경에서의 구조 건전성 |
| Coupling loss | 광학 인터페이스에서 발생하는 손실 |

SpaceX 자체 Starlink 광통신 장치가 이 우주 제조 섬유를 사용한다는 근거는 확보하지 못했다. 두 기술을 임의로 연결하지 않는다.

## 17. 광통신용 재료의 성능을 해석하는 법

광섬유 감쇠는 dB 또는 거리당 dB로 나타낼 수 있다. dB는 로그 비율이므로 백분율과 직접 동일하지 않다.

[H] 일반 지상 실험실 계측 예제로 동일 단위의 입력 광량과 출력 광량이 100과 50이면 손실은 10 log10(100/50)≈3.0103 dB다. 입력과 출력의 기준 및 계측 조건이 같다는 가정이다. 특정 우주 섬유의 손실률이 아니다.

| 결과 | 별도로 필요한 근거 |
|---|---|
| 긴 섬유 생산 | 끊김·치수 등 물리 기록 |
| 낮은 광 감쇠 | 파장과 길이, 계측 조건이 정의된 시험 |
| 안정적인 제품 | 반복 환경 및 구조 신뢰성 |
| 상용 제품의 가치 | 연결부·공정·시스템 비용과 고객 요구 |

SpaceX의 우주 수송이 고품질 소재를 반환하는 서비스에 기여할 수 있으나 실제 우주 제품의 경제성과 품질은 소재 공급자의 증거로 검증해야 한다.

## 18. 기타 미세중력 재료 기술

ISS National Lab의 공개 연구 분류 [S29,S30]에 따르면 미세중력 재료 연구에는 결정 성장, 박막 형성, 세라믹·금속 재료, 유리와 계면 현상 등이 포함된다.

| 분야 | 기대 연구 가치 | 검증해야 할 결과 |
|---|---|---|
| Thin-layer deposition | 층의 균일성과 계면 특성 | 실제 두께·결함 분포 |
| Inorganic crystals | 재료 결정 구조 특성 | 물성 및 반복 수율 |
| Optical glass | 원하지 않는 결정 형성 및 물성 | 감쇠·신뢰성 |
| Ceramics | 정밀 구조 및 물성의 연구 | 형상·기계적 특성 |
| Containerless processing | 용기와의 접촉 영향에 관한 연구 | 오염·구조·재현성 |

기존 지상 공정을 능가하는지 여부는 각 연구의 실제 제품과 비교 조건에 달려 있다. 일반 물리 원리를 특정 연구의 성공률 또는 실제 생산 절차로 해석하지 않는다.

# Part IV. 민간 유인 비행의 과학·의료 계측

## 19. Inspiration4: 2021년 민간 자유 비행의 연구 기록

SpaceX의 2021-09-18 공식 업데이트는 Inspiration4가 3일간의 민간 비행을 완료했다고 보고했다 [S12]. 연구팀은 2024년 Nature에서 4명의 승무원에 대한 여러 생리적·분자적 관측 결과를 발표했다 [S13].

공개 논문의 결론은 짧은 우주 비행 이후 다양한 생리·스트레스 관련 변화가 관측되었고, 측정한 여러 지표가 귀환 이후 초기 상태에 가까워졌다는 것이다. 이 결과는 관측한 연구 항목과 4명의 참여자에 관한 것이다. 일반인의 우주 비행 안전성이나 장기간 임무의 무위험성을 보장하지 않는다.

| 분야 | 일반적 연구 방법의 의미 |
|---|---|
| Wearables | 시간에 따른 생리적 관측 |
| Ultrasound | 음파를 통한 영상 관측 |
| Multi-omics | 분자 수준의 여러 데이터 계층을 함께 해석 |
| Neurocognitive assessment | 인지 기능 관련 평가 |
| Ocular alignment | 눈의 정렬 관련 관측 |
| Baseline | 비교 기준이 되는 이전 상태 |

## 20. SOMA: Space Omics and Medical Atlas

2024-06-11 Nature의 SOMA 논문은 여러 우주 임무의 임상·분자 및 생리 자료를 연결하는 연구 자원과 바이오뱅크를 소개한다 [S31]. 우주 생명과학 데이터는 한 개의 측정값뿐 아니라 시간·연구 조건·자료 출처·분석 방법 등을 함께 해석해야 한다.

| 데이터 계층 | 의미 |
|---|---|
| Genomics | 유전 정보에 관한 분석 |
| Transcriptomics | RNA 수준의 유전자 발현 관련 분석 |
| Epigenomics | 유전자 조절 상태에 관한 분석 |
| Proteomics | 단백질 수준 분석 |
| Metabolomics | 대사물질에 관한 분석 |
| Phenotype | 관측한 형질·생리 상태 |
| Metadata | 데이터의 조건, 단위, 버전, 연구 구성 |

각 데이터 계층은 다른 실험, 단위 및 통계 모델을 사용할 수 있다. 여러 데이터가 같은 참여자에서 발생했을 경우 독립 표본 수를 단순 합산하지 않는다. 실제 개인 데이터의 재식별, 비공개 자료 접근 또는 개별 건강 추정은 수행하지 않았다.

## 21. Fram2: 의료 영상과 과학 장비

Fram2는 2025-03-31부터 04-04까지 진행된 민간 유인 임무다. SpaceX가 운영한 비행에서 첫 인체 의료 X선 영상의 우주 실증이 이루어졌다는 연구팀과 MIT의 공개 기록을 확인했다. [S14,S15,S32]

| 실증 | 확인한 의미 |
|---|---|
| 인체 X선 영상 | 우주 환경에서의 의료 영상 장비 사용 가능성 시연 |
| 우주 환경 관측 | 해당 비행의 새로운 과학 연구 기회 |
| 기타 연구 | 임무가 공개한 건강·환경·인체 기능 연구 |
| 연구 개수 | MIT 보도 기준 22개 |
| 임상 평가 | 실제 다양한 질환의 진단 정확도와 의료 안전성은 별도 검증 |

X선 영상이 얻어졌다는 것은 장비의 실증 성과이지 우주에서 모든 의료 진단 기능을 확보했다는 의미가 아니다. 안전한 의료 영상 사용은 규제와 전문 의료인의 판단에 따르며 실제 촬영·피폭 설정 또는 의료 절차를 제공하지 않는다.

## 22. 의료 영상 및 계측 기술을 공학적으로 비교

| 기술 | 정보 취득 방식 | 검증 지표의 예 |
|---|---|---|
| X-ray radiography | X선의 물질 투과 및 감쇠 차이 | 영상 품질·정확성 및 안전 근거 |
| Ultrasound | 음파의 전달과 반사 | 영상 품질, 사용 조건 |
| MRI | 자기공명에 의한 영상 정보 | 조건별 영상 품질, 계측 일관성 |
| Wearable sensor | 신체 관련 신호의 시간적 측정 | 교정, 관측 완전성 |
| Cognitive assessment | 정의된 인지 과제에 관한 결과 | 측정의 재현성과 해석의 범위 |

장비가 정상 작동하는 것과 측정값이 실제 상태를 타당하게 반영하는 것은 별개다. 실제 의료 판단이나 진단 정확성을 평가할 때는 연구 설계, 표본 및 기준 측정의 증거가 필요하다.

## 23. Axiom Ax-4와 국제 연구 협업

SpaceX 공식 임무 기록과 NASA의 2025년 성과 자료를 비교했다. [S16,S33]

| 항목 | 확인한 내용 |
|---|---|
| 발사 | 2025-06-25 |
| 귀환 | 2025-07-15 |
| 전체 우주 체류 | 약 20일 |
| ISS 체류 | 18일 |
| 연구 및 교육 활동 | 60건 이상 (NASA 분류) |
| 역할 | SpaceX 운송, Axiom 민간 임무, NASA·국제 기관 및 개별 연구팀 |

60건 이상에는 교육 활동도 포함된다. 모든 활동이 독립적인 동료심사 연구 논문에 해당하는 것은 아니다. 최초 ISS 방문 관련 국제 성과와 개별 과학 연구의 성공 여부도 별도다.

## 24. NASA의 민간 우주비행 프로그램 일정

| 임무 | 공개된 일정 | 확인 수준 |
|---|---|---|
| Ax-1 | 2022년 4월 | 완료 이력 |
| Ax-2 | 2023년 5월 | 완료 이력 |
| Ax-3 | 2024년 1월 | 완료 이력 |
| Ax-4 | 2025년 6~7월 | 완료 이력 |
| Ax-5 | 2027년 1월 이후 목표 | NASA 선정 및 계획 |
| Vast의 첫 민간 ISS 임무 | 2027년 여름 이후 목표 | NASA 선정; SpaceX 운송 계약 |
| Voyager VOYG-1 | 2028년 이후 목표 | NASA 선정; 확인한 NASA 발표에는 발사 사업자 특정 없음 |

[S17–S20]. NASA 프로그램의 임무 순번과 SpaceX가 자체적으로 분류하는 민간 자유 비행을 혼합하지 않는다. 발사 사업자가 공식 발표에서 명시되지 않은 Voyager의 계약을 SpaceX 확정 계약으로 기록하지 않았다.

# Part V. 상업 정거장 및 연구 기반 시설

## 25. Vast Haven-1과 Haven Station

Vast는 2026-01-20 Haven-1 통합 시작과 당시 2027년 1분기 발사 준비 목표를 발표했다 [S21]. 2026-12-15 NASA CLD 제안서 제출에 관한 회사의 업데이트는 구조·전력·소프트웨어·환경관리 등 여러 하위 시스템의 개발과 통합 진척을 설명한다 [S22]. 12월 22일의 회사 최신 자료는 2027년 발사 목표로 표현했다 [S34].

| 사실 또는 목표 | 날짜 및 의미 |
|---|---|
| Haven Demo | 회사 발표상 2025년 비행, 2026년 2월 임무 종료 |
| Haven-1 | 통합 및 시험 중인 독립형 유인 정거장 개발품 |
| 발사 목표 | 최신 2026-12-22 회사 표현은 2027년 |
| 발사 계약 | Falcon 9 발사 계약 [S21] |
| 승무원 운송 | SpaceX Dragon 이용 계획 [S22] |
| Haven Station | NASA 차세대 정거장 사업에 제안한 후속 제품 |
| NASA CLD | 제안서 제출과 사업자 선정·실제 인증은 별개 |

Haven-1은 Vast의 우주정거장이다. SpaceX가 전체 정거장을 자체 설계하거나 제작한다는 뜻이 아니다. 1월의 1분기 목표를 12월 현재 확정된 일정으로 바꾸어 쓰지 않았다.

## 26. Axiom Station과 모듈형 개발

Axiom의 공식 사이트는 첫 모듈의 주요 구조 제작 진행 및 향후 전력·열·거주·연구 관련 모듈로의 확대 구상을 설명한다 [S35]. 2026-10-05 Axiom과 Redwire의 공식 발표는 두 번째 모듈의 전개형 태양전지판에 관한 후속 계약을 알렸다 [S36].

~~~mermaid
flowchart LR
    A[정거장 운영 기관] --> B[공통 인프라]
    B --> C[거주 기능]
    B --> D[연구 및 제조 기능]
    B --> E[전력·열 기능]
    F[SpaceX 등 운송 서비스] --> A
    C --> G[실제 운용과 자격 증거]
    D --> G
    E --> G
~~~

기능을 나눈 개념도이며 실제 정거장 조립 계획이나 우주 도킹 절차가 아니다. Axiom Station의 개별 개발과 Ax 민간 비행 서비스 또한 서로 다른 사업이다.

## 27. NASA Commercial LEO Destinations: 상용 인프라의 평가

NASA는 2026-10-09 민간 저궤도 정거장 사업의 최종 제안 요청을 발표했다 [S37]. 당시 제안서 제출 기한은 12월 8일, 계약 선정 기대 시점은 2027년 봄이다. Vast는 12월 15일 제안서를 제출했다고 공개했다 [S22].

| 평가 영역 | 일반 검토 근거 |
|---|---|
| 개발 | 제품 요구와 검증 증거 |
| 인도 | 해당 제품의 실제 통합·시험 결과 |
| 인증 | NASA 등 책임 기관의 적용 범위와 공식 판단 |
| 운영 | 승무원 및 연구 서비스의 실제 이행 |
| 지속가능성 | 정부 및 민간 고객의 수요, 운영 비용과 책임 |

제안된 제품이 이미 NASA에 선정되었다고 기록하지 않는다. 현재 ISS 후속 정거장의 운송 서비스가 어느 기업에 귀속되는지 역시 확인한 계약 범위를 넘어 단정하지 않는다.

## 28. 연구 시설의 인터페이스: Glovebox와 공통 서비스

NASA의 Microgravity Science Glovebox(MSG) 공식 개요 [S38]는 미세중력 과학 실험을 지원하는 밀폐 연구 공간과 전력·냉각·관측·데이터 지원 기능을 소개한다. 공표 작업 공간은 255 L이며 전력과 냉각 능력은 각각 1,000 W다.

이 수치는 특정 ISS 연구 시설의 공식 일반 사양이지 모든 상용 우주 연구 장비나 Starfall의 허용 조건이 아니다. 실제 실험마다 적용되는 승인 조건이 다르다.

| 시설 기능 | 연구 품질 및 통합의 의미 |
|---|---|
| Containment | 연구 환경과 주변 공간의 경계 |
| Power | 장비의 전기적 요구와 제공 자원의 일치 |
| Thermal | 연구 장비에서 발생하는 열의 관리 |
| Data | 연구 및 장비 상태의 관측 기록 |
| Mechanical interface | 제품의 설치 및 적합성에 대한 증거 |
| Shared resources | 여러 고객 사이의 자원 요구와 책임 |

정거장과 무인 연구 플랫폼 모두 공통 인터페이스를 표준화하면 다양한 고객 장비를 통합하는 비용을 줄일 가능성이 있다. 실제 자원 공급 및 이용률은 별도의 운영 데이터가 필요하다.

# Part VI. 과학 계측·연구 데이터 및 검증

## 29. NASA OSDR: 실제 공개 연구 자료의 위치

NASA Open Science Data Repository(OSDR)는 우주 생명과학의 여러 종류의 데이터와 메타데이터를 통합하는 공식 자원이다 [S39,S40]. 다음 연구의 공개 카탈로그 페이지를 확인했다. 이 작업에서 원시 개인 생물학 데이터는 다운로드하거나 분석하지 않았다.

| 공개 연구 ID | 자료 범주 | DOI / 링크 |
|---|---|---|
| OSD-570 | Inspiration4 면역세포 관련 다중오믹스 연구 | [10.26030/41s1-j243](https://osdr.nasa.gov/bio/repo/data/studies/OSD-570) |
| OSD-575 | 혈청·대사 및 관련 분석 | [10.26030/mc5d-p710](https://osdr.nasa.gov/bio/repo/data/studies/OSD-575/) |
| OSD-687 | T세포 히스톤 변형 관련 탐색 연구 | [10.26030/20sc-dv30](https://osdr.nasa.gov/bio/repo/data/studies/OSD-687) |

특히 OSD-687 페이지는 접근 제한 파일의 요청이 일시 중단되었다고 표시했다. 공개 메타데이터와 실제 원시 데이터 접근 권한은 별개다. 표에 링크가 있다고 모든 파일을 열람할 수 있다는 보장은 아니다. 개인 생명과학 데이터는 동의 및 제공 조건을 존중해야 한다.

## 30. FAIR, ISA 및 데이터 추적성

NASA OSDR의 데이터 처리 개요는 표준화된 메타데이터, ISA(Investigation-Study-Assay) 프레임워크와 FAIR 원칙을 설명한다. [S40]

| 개념 | 의미 |
|---|---|
| Findable | 필요한 자료를 찾을 수 있음 |
| Accessible | 정해진 조건과 권한에 따라 자료를 이용할 수 있음 |
| Interoperable | 공통 형식·표준·의미를 통해 다른 시스템과 연결 가능 |
| Reusable | 출처·권한·연구 조건을 확인하고 재사용 가능 |
| Investigation | 연구의 상위 범위 |
| Study | 해당 연구의 비교 및 설계 구조 |
| Assay | 특정 분석 또는 측정의 단위 |
| Provenance | 데이터 생성 및 처리 이력 |

FAIR에서 Accessible은 무조건적인 전체 공개와 동일하지 않다. 데이터가 공개되더라도 참여자 동의·개인정보·라이선스·제한조건을 고려해야 한다.

## 31. 연구 데이터의 스키마와 추적성 예시

~~~mermaid
flowchart LR
    P[연구 프로젝트 ID] --> B[독립 연구 단위 ID]
    B --> S[시료·관측 ID]
    S --> E[원시 기록의 참조 및 출처]
    E --> V[분석 코드·버전·설정]
    V --> R[계산된 결과]
    R --> Q[검토 및 재현성]
~~~

| 필드 | 의미 |
|---|---|
| project_id | 연구 또는 제품 평가의 식별자 |
| independent_unit | 실제로 독립한 실험 단위 |
| observation_id | 한 관측의 고유 식별자 |
| group | 비교 범주 |
| metric / unit | 관측량과 단위 |
| observed_at | 관측 시점 |
| status | 유효·결측·제외 등의 명시적 상태 |
| source_ref | 원자료 및 자료 버전 |
| analysis_version | 결과 생성 코드의 버전 |
| limitation | 알려진 해석의 제약 |

시료 ID와 실제 참여자 ID를 혼합하지 않고, 본인에게 권한이 없는 개인 식별 자료를 수집하지 않는다. 공개 과학 데이터의 기술적 검토는 비공개 자료 접근을 의미하지 않는다.

## 32. 측정값이 많아도 독립 표본이 많다는 뜻은 아니다

Pseudoreplication(의사반복)은 독립적이지 않은 반복 측정 등을 독립 표본으로 간주하여 불확실성을 과소평가할 수 있는 통계 문제이다.

[H] 일반 지상 재료 시험에서 독립 시험품 4개를 각각 5회 측정했다고 가정한다.

| 관측 방식 | 데이터 수 |
|---|---:|
| 독립 시험품 | 4개 |
| 시험품당 반복 측정 | 5회 |
| 전체 측정 | 20개 |
| 독립 시험품 단위 통계의 표본 수 | 4개 |

모든 측정이 유용하지만 독립 시험품 사이의 차이와 한 시험품에서의 반복 측정 오차는 다른 변동이다. 단순히 20개를 독립이라고 입력하면 실제 연구 설계를 반영하지 않는다.

Inspiration4 같은 소규모 승무원 연구에서도 여러 시점 또는 여러 분자 지표가 측정되었다는 사실은 참여자 수를 늘리지 않는다. 일반화에는 모집단·설계·반복 연구 및 불확실성을 고려해야 한다.

## 33. 쌍 비교의 가상 교육용 데이터

아래는 실제 생물학 연구나 우주 장비와 무관한 가상의 지상 재료 검사값이다. A/B 조건의 독립 시험품을 같은 ID로 비교한다. 단위는 임의의 품질 점수(Quality unit)다.

| 독립 재료 단위 | A | B | B-A |
|---|---:|---:|---:|
| P01 | 80 | 82 | 2 |
| P02 | 81 | 85 | 4 |
| P03 | 78 | 81 | 3 |
| P04 | 83 | 84 | 1 |
| P05 | 79 | 84 | 5 |
| P06 | 82 | 미관측 | — |

완전한 쌍만 이용한 단순 평균 차이는 (2+4+3+1+5)/5=3이다. 독립 완전 쌍 n=5이며, 전체 등록 단위는 6개이다. 불완전 쌍이 우연히 발생하지 않았다면 이 단순 계산에 편향이 있을 수 있다.

실습에서는 평균 차이와 표본 표준편차, 평균 차이의 표준오차, 결측 수를 구분한다. 단순 차이가 실제 인과 효과나 제품 자격을 입증하는 것은 아니다. 실제 과학 연구에서는 분석 계획·분포·교란·다중 비교 및 연구 윤리를 고려한다.

## 34. 측정 불확실성과 검사 한계

| 개념 | 연구 및 하드웨어 검증의 공통 가치 |
|---|---|
| Accuracy | 기준값에 대한 측정의 일치 정도 |
| Precision | 반복 측정 간 산포 |
| Calibration | 기준과의 비교에 관한 기록 |
| Resolution | 장비가 구별할 수 있는 작은 변화 |
| Drift | 시간에 따른 측정 특성의 변화 |
| Repeatability | 같은 조건에서 반복 측정의 변동 |
| Reproducibility | 서로 다른 조건이나 독립 실험에서의 일관성 |
| Detection limit | 해당 분석으로 관측하기 어려운 신호 범위 |
| Missing data | 결과가 관측되지 않은 상태 |

[A] SpaceX의 우주 과학 고객이 받는 자료는 단순히 센서 값의 모음이 아니다. 고객이 해석할 수 있도록 측정 조건과 버전, 단위, 결측 여부, 검토 범위가 함께 보존되어야 한다. 실제 Starfall 계측기의 내부 설계와 성능은 공개 자료에서 확인되지 않았다.

## 35. 상업적 연구품의 유효 비용: 발사비가 전부가 아니다

[H] 일반 지상 제조 서비스의 가상 비용 단위 CU(cost unit)로 단순 계산한다.

| 항목 | 가상 비용 |
|---|---:|
| 연구 장비·재료 | 1,200 CU |
| 제조 서비스 | 2,000 CU |
| 운송 및 물류 | 900 CU |
| 검사 및 데이터 분석 | 700 CU |
| 총계 | 4,800 CU |
| 적합한 제품 | 80개 |
| 양품당 비용 | 60 CU |

단순 가상 모델은 개발비·자본 비용·세금·실패 및 기회비용·수요·시간을 생략했다. 실제 Starfall 가격이나 제품 비용을 나타내지 않는다.

| 결정 | 필요한 근거 |
|---|---|
| 새로운 제조법 채택 | 같은 기준으로 비교한 물성 및 비용 |
| 제조 규모 확대 | 실제 반복 배치 및 수율 |
| 품질 시스템 변경 | 변경 전후의 적합품 기록 |
| 고객 서비스 확대 | 계약뿐 아니라 결과물의 반복 인도 |

## 36. Post-Silicon Validation 및 시스템 검증과 연결

| 우주 연구 제품의 과제 | 반도체/전자 검증에서 공통되는 역량 |
|---|---|
| 연구 장비 구성의 일치 | 보드·펌웨어·RTL·실리콘 개정 및 추적성 |
| 계측의 품질 | SI/PI, 교정, PVT 조건과 측정 불확실성 |
| 연구 결과 기록 | 로그·타임스탬프·데이터 무결성 |
| 독립 시험 단위 | 반복 측정과 독립 보드/로트의 구분 |
| 비교 실험 | 기준 구성과 변경 구성의 일관된 평가 |
| 데이터 처리 재현성 | 같은 입력, 코드 버전 및 결과의 보존 |
| 결과물 검사 | 자격·수락·서비스 가치의 구분 |
| 자료 결측 | 실제 오류와 관측할 수 없는 상태의 분리 |

이 연계는 일반 검증 방법의 비교다. 특정 ARM, FPGA, PCIe, SerDes 또는 소프트웨어가 Starfall에 탑재되어 있다는 주장이 아니다.

## 37. 기술 리뷰 회의의 증거 매트릭스

| 검토 항목 | 공개 증거 | 상태 |
|---|---|---|
| Starfall 첫 시험 발사 | S01 | 확인 |
| 두 번째 시험 발사 | S02,S03 | 확인 |
| BentoBox 계약 | S04,S05 | 계약 발표 |
| COSMOS 선정 | S06–S08 | 선정 및 계획 |
| 실제 민간 연구품의 반환과 품질 | 이 조사에서는 자료 미확인 | OPEN |
| 동일 Starfall 자산의 반복 재비행 | 자료 미확인 | OPEN |
| 실제 고객별 원가·양품 생산 | 자료 미확인 | OPEN |
| Varda W-1 특정 물질 연구 | S09 | 해당 연구 결과 |
| 광섬유 생산 기록 | S10,S11 | 해당 고객 실증 |
| 의료 영상 | S14,S15 | 단일 임무 실증 |
| 민간 정거장 | S21,S22,S35,S37 | 개발·계획 |

다른 회사의 연구품이나 다른 플랫폼의 의료 실증을 Starfall의 기능 검증으로 이전하지 않는다. 증거 상태는 실제 내부 개발의 완료 여부를 판정하는 공식 인증 자료가 아니다.

# Part VII. 재현 가능한 독립 실습

## 38. 실행 코드와 연구 기록 감사

[spacex-research-evidence-lab.mjs](spacex-research-evidence-lab.mjs)는 가상 지상 재료 쌍 비교, 수율 분모, 결측·중복 검사, 광 감쇠 산술 및 일반 양품당 비용 계산을 하나의 오프라인 JavaScript 파일로 구현한다.

~~~bash
node spacex-research-evidence-lab.mjs
~~~

Node.js 18+ 및 표준 JavaScript. 외부 서비스나 실제 장비에 접속하지 않으며, 우주 임무·의료·생물학 실험을 제어하지 않는다. 이 코드의 계산과 입력 검사가 실제 과학 연구의 적합성을 증명하는 것은 아니다.

### 38.1 실제 실행 결과

작성 과정에서 저장한 MJS 파일과 같은 함수와 데이터를 V8 JavaScript 환경에서 실행하였다. 별도 Node.js CLI 실행 및 실제 장비 시험은 하지 않았다. 입력은 모두 **가상의 지상 재료 시험 데이터**이다.

| 검증 및 계산 항목 | 실행 결과 |
|---|---:|
| 등록된 독립 시험품 | 6 |
| 완전한 비교 쌍 | 5 |
| 불완전한 비교 쌍 | 1 |
| 완전 쌍의 평균 차이 | 3 |
| 차이의 표본 표준편차 | 1.581139 |
| 평균 차이의 표준오차 | 0.707107 |
| 반환율 | 95.00% |
| 반환품 중 적합률 | 84.21% |
| 초기 투입 대비 적합률 | 80.00% |
| 가상 총비용 | 4800 CU |
| 가상 양품당 비용 | 60 CU |
| 일반 광학 손실 계산 | 3.010300 dB |
| 독립 시험품 vs 전체 반복 읽기 | 4 / 20 |

표준오차는 완전한 쌍의 차이들이 서로 독립이라는 교육 예제의 가정에서 계산한 값이다. 결측이 있는 모집단 전체의 효과를 보장하지 않는다. 실제 유의성 검정이나 인과 효과 평가를 하지 않았으며 실험의 분포·교란·독립성과 다중 비교는 별도의 연구 설계에서 검토해야 한다.

**자체 시험 28개 PASS / 0개 FAIL.** 중복 독립 ID, 명시하지 않은 결측값, 불일치 수율, 0 분모, 잘못된 광량과 반복 측정 수를 포함하여 계산의 정확성과 입력 오류를 검사했다. 실제 Starfall 제조품·위성·의료 연구의 검증 결과는 아니다.

## 39. 원문·증거 지도

확인일 2026-12-28. 공식 HTML, 공개 기사, 연구 논문의 초록·공개 설명 및 OSDR 카탈로그를 검토했다. 전체 학술논문·자료 파일을 재분석하거나 현장 시험을 하지 않았다. Starfall 공식 상세 페이지는 직접 접근 불가였으므로 공개 사건과 고객·기관 자료를 중심으로 분석했다.

| ID | 원문 | 사용 범위 |
|---|---|---|
| S00 | [SpaceX 공식 홈페이지](https://www.spacex.com/) | Starfall 차량 목록 |
| S01 | [Spaceflight Now, 2026-06-23](https://spaceflightnow.com/2026/06/23/live-coverage-spacex-to-launch-reentry-capsule-demo-mission-called-starfall/) | 첫 발사 및 분리 확인 보도 |
| S02 | [SpaceX Bandwagon-5, 2026-10-20](https://www.spacex.com/launches/bandwagon5) | 두 번째 발사 및 32개 탑재물 |
| S03 | [Space.com, 2026-10-20](https://www.space.com/space-exploration/launches-spacecraft/spacex-starfall-return-capsule-launch-bandwagon-5-rideshare-mission) | 두 번째 Starfall 비행 보도 |
| S04 | [Space Cargo Unlimited, 2026-09-15](https://space-cu.com/blog-posts/space-cargo-unlimited-signs-contract-to-conduct-in-space-manufacturing-aboard-spacex%E2%80%99s-starfall-re-entry-vehicle) | BentoBox 고객 계약 및 목표 |
| S05 | [Luxembourg Space Agency, 2026-09-16](https://space-agency.public.lu/en/news-events/news/2026/space-cargo-unlimited-signs-contract-to-conduct-in-space-manufacturing-aboard-spacexs-starfall-re-entry-vehicle.html) | 계약과 2028년 이후 계획 교차 확인 |
| S06 | [ARPA-H COSMOS, 2026-12-10](https://arpa-h.gov/news-and-events/arpa-h-cosmos-initiative-launches-single-largest-human-tissue-experiment-outer) | 연구 가설, 사업 구조 및 계획 |
| S07 | [ARPA-H SpaceX award](https://arpa-h.gov/explore-funding/awards/4823) | SpaceX 역할 및 최대 지원 금액 |
| S08 | [ARPA-H Space Tango award](https://arpa-h.gov/explore-funding/awards/4822) | 자율 실험 플랫폼 및 최대 지원 금액 |
| S09 | [Bauser et al., npj Microgravity, 2026-04-08](https://doi.org/10.1038/s41526-026-00594-0) | Varda의 우주 제조 및 반환 안정성 연구 |
| S10 | [NASA 2024 ISS achievements](https://www.nasa.gov/missions/station/iss-research/nasas-2024-international-space-station-achievements/) | Flawless Space Fibers의 누적 생산 기록 |
| S11 | [ISS National Lab, 2024-02-14](https://issnationallab.org/press-releases/release-ng20-flawless-photonics-fiber-optics/) | NG-20 운송과 ZBLAN 연구 장비 |
| S12 | [SpaceX Updates, Inspiration4 2021-09-18](https://www.spacex.com/updates/starship-2025) | 실제 임무 결과 |
| S13 | [Nature, Molecular and physiological changes in the SpaceX Inspiration4 civilian crew, 2024](https://doi.org/10.1038/s41586-024-07648-x) | 4인·3일 연구의 공개 초록 |
| S14 | [SpaceXray project](https://www.spacexray.org/home) | 의료 영상 실증의 연구팀 설명 |
| S15 | [MIT News, 2025-04-07](https://news.mit.edu/2025/3-questions-lonnie-petersen-first-medical-x-ray-taken-in-space-0407) | Fram2 영상 연구 및 임무의 과학 활동 |
| S16 | [SpaceX Ax-4, 2025-06-25~07-15](https://www.spacex.com/launches/ax4) | 발사·귀환 및 전체 기간 |
| S17 | [NASA Private Astronaut Missions](https://www.nasa.gov/humans-in-space/private-astronaut-missions/) | 프로그램 및 임무 이력 |
| S18 | [NASA Ax-5 선정, 2026-01-30](https://www.nasa.gov/news-release/nasa-selects-axiom-space-for-fifth-private-mission-to-space-station/) | 미래 계획 |
| S19 | [NASA Vast 선정, 2026-02-12](https://www.nasa.gov/news-release/nasa-selects-vast-for-sixth-private-mission-to-space-station/) | SpaceX 수송 계약 및 계획 |
| S20 | [NASA Voyager 선정, 2026-04-15](https://www.nasa.gov/news-release/nasa-selects-voyager-for-seventh-private-mission-to-space-station/) | 미래 임무, 발사 사업자는 해당 발표에서 특정되지 않음 |
| S21 | [Vast, 2026-01-20](https://www.vastspace.com/updates/vast-advances-haven-1-into-integration-phase) | Haven-1 통합 및 당시 일정 |
| S22 | [Vast, 2026-12-15](https://www.vastspace.com/updates/vast-submits-proposal-to-nasas-commercial-leo-destinations-cld-program) | 제안서 제출과 통합 진척 |
| S23 | [Luxembourg Space Agency Space Cargo directory](https://space-agency.public.lu/en/space-directory/space-cargo.html) | 연구 플랫폼의 일반 역할 |
| S24 | [ARPA-H COSMOS program](https://arpa-h.gov/explore-funding/programs/cosmos) | 연구 목적 |
| S25 | [NASA What is Microgravity?](https://www.nasa.gov/centers-and-facilities/glenn/what-is-microgravity/) | 자유낙하 및 미세중력 |
| S26 | [NASA Benefits of Microgravity](https://www.nasa.gov/missions/station/the-benefits-of-microgravity/) | 재료·유체 현상 |
| S27 | [NASA Zero Gravity Research Facility](https://www.nasa.gov/centers-and-facilities/glenn/zero-gravity-research-facility/) | 지상 시설의 관측 시간 |
| S28 | [Varda publication record, ChemRxiv 2024](https://www.varda.com/science/return-of-the-ritonavir) | 연구의 초기 공개와 동료심사 구분 |
| S29 | [ISS National Lab: Advanced Manufacturing and Materials](https://issnationallab.org/research-and-science/space-research-overview/research-areas/in-space-production-applications/advanced-manufacturing-and-materials/) | 연구 분야 및 재료 원리 |
| S30 | [ISS National Lab: In-Space Production Applications](https://issnationallab.org/research-and-science/space-research-overview/research-areas/in-space-production-applications/) | 산업 연구 범주 |
| S31 | [Nature, The Space Omics and Medical Atlas, 2024](https://doi.org/10.1038/s41586-024-07639-y) | 통합 데이터 자원 개념 |
| S32 | [Fram2 official mission](https://f2.com/) | 임무 및 연구 목표 |
| S33 | [NASA Johnson’s 2025 Milestones](https://www.nasa.gov/centers-and-facilities/johnson/nasa-johnsons-2025-milestones/) | Ax-4 ISS 체류 및 연구·교육 활동 |
| S34 | [Vast, 2026-12-22](https://www.vastspace.com/updates/space-food-facility) | 최신 2027년 Haven-1 목표 |
| S35 | [Axiom Station](https://www.axiomspace.com/axiom-station) | 모듈형 정거장 개발 계획 |
| S36 | [Axiom/Redwire, 2026-10-05](https://www.axiomspace.com/release/redwire-follow-on-contract-second-module) | 태양전지판 후속 계약 |
| S37 | [NASA, 2026-10-09](https://www.nasa.gov/news-release/nasa-seeks-us-industry-plans-for-commercial-space-stations/) | 민간 정거장 제안 요청과 선정 목표 |
| S38 | [NASA Microgravity Science Glovebox](https://www.nasa.gov/glenn/glenn-expertise-space-exploration/physical-sciences-program/science-facilities-on-the-iss/microgravity-science-glovebox-msg/) | 공표 연구 시설 기능과 제원 |
| S39 | [NASA OSDR](https://science.nasa.gov/biological-physical/data/osdr/) | 통합 공개 데이터 자원 |
| S40 | [NASA OSDR Data Processing](https://science.nasa.gov/biological-physical/data/osdr/osdr-data-processing/) | FAIR 및 ISA, 데이터 품질 |
| S41 | [Reuters, 2026-09-15](https://www.reuters.com/business/media-telecom/spacexs-first-starfall-customer-is-european-mission-integrator-space-cargo-2026-09-15/) | 유럽 고객 계약 교차 보도 |
| S42 | [NASA OSD-570](https://osdr.nasa.gov/bio/repo/data/studies/OSD-570) | 공개 연구 카탈로그 |
| S43 | [NASA OSD-575](https://osdr.nasa.gov/bio/repo/data/studies/OSD-575/) | 공개 연구 카탈로그 |
| S44 | [NASA OSD-687](https://osdr.nasa.gov/bio/repo/data/studies/OSD-687) | 연구 카탈로그 및 제한 파일 접근 안내 |

## 40. 결론

Starfall의 등장은 SpaceX의 우주 운송을 고객의 연구 및 제조 결과물 반환으로 확장하는 중요한 기술적 변화다. 2026년 12월의 COSMOS 선정과 9월의 BentoBox 고객 계약은 개발·사업의 실제 근거이지만, 2028년 임무가 이미 수행됐거나 특정 연구 가설이 검증된 것은 아니다.

Varda의 동료심사 결과, 우주 광섬유 생산, Inspiration4·Fram2·Axiom의 연구 기록, OSDR의 공개 메타데이터는 우주 연구의 제품화에 필요한 실제 증거의 예이다. SpaceX가 모든 고객 연구와 기술을 직접 소유·개발한다고 주장하지 않는다.

수석 기술 리더라면 운송 성공, 연구 장비의 기능, 결과 데이터, 반환된 제품의 품질, 독립 과학 분석, 반복 생산 및 서비스 경제성을 서로 구분한다. 현재 공개되지 않은 실제 Starfall 성능·민간 연구품 수율·운용비와 내부 하드웨어 구현은 미확인으로 남겼다.

[항공우주 목차](README.md) · [독립 실행 코드](spacex-research-evidence-lab.mjs)
