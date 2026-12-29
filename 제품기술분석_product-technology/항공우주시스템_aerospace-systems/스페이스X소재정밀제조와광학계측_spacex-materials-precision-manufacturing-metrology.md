# SpaceX 소재·정밀 제조·광학 계측 — 독립 기술 리더 리뷰
## Materials & Processes · Optomechanics · Solar characterization · Supplier quality · MSA/SPC/DOE

**공개 자료 확인일: 2026-12-29 KST.** 기존 SpaceX 기술 시리즈에서 소재와 생산에 관한 새로운 공개 근거를 심화한다. 특히 Starlink 소비자 단말의 기계 정밀 부품, 광학 제조의 일반적 계측, 태양전지 소재 특성 평가, 공급업체 품질 및 가상 제조 데이터의 분석에 집중한다. 회사 내부 직원의 보고서, 실제 제품 설계, 생산 인증 또는 실물 검증 결과가 아니다. 공개 직무의 기술 범위와 일반 공학 원리를 구분하며, 우주 발사체의 구체적 제작 조건·치수·공정 레시피·추진 및 구조 설계·비행 하드웨어의 합격 한계는 다루지 않는다.

- 이전: [Starship 재사용](스타십V3완전재사용기술리뷰_starship-v3-flight16-engineering-review.md) · [SpaceX 핵심 포트폴리오](스페이스X핵심기술포트폴리오_spacex-technology-portfolio.md) · [Starmind·반도체 제조](스페이스X차세대컴퓨팅과반도체제조_spacex-starmind-silicon-space-systems.md) · [실리콘 검증과 시험 자동화](스페이스X실리콘검증과시험자동화_spacex-silicon-validation-test-infrastructure.md).
- [독립 실행 코드](spacex-manufacturing-metrology-lab.mjs).
- J: 공개 직무 설명 / S: 표준 및 연구기관 공개 자료 / A: 독립 공학 해석 / H: 가상 지상 교육 데이터 / U: 미확인.
- 구체적인 기술의 존재를 채용 자료에서 확인했더라도 각 제품에 사용된 재료 조성, 업체, 공정 조건, 양산 성과는 별도의 증거가 필요하다.

## 0. Executive review — 제조 기술을 제품 경쟁력으로 전환하는 방법

| 공개된 기술 조직 및 업무 | 확인한 공개 범위 | 기술 리더의 해석 |
|---|---|---|
| Starlink 금속 재료 [J01] | 금속 접합·재료 특성·파면 분석·공급 품질 | 소재 단품의 특성과 접합·조립품의 결과는 구별해야 한다. |
| Starlink 재료 공급 [J02] | 원자재·소모품 평가, 공정·공급망 협업 | 공급처 변경의 비용 절감과 제품 적합성은 별개다. |
| Starmind 재료 접합 [J03] | 컴퓨팅 및 열 관련 금속 조립품 개발 | 전자제품의 열·전기·기계 경계와 재료 신뢰성의 연계 |
| Starlink 기계 계측 [J04] | CMM·GD&T·GR&R·Cp/Cpk·AI 영상 검사 | 생산 변동과 측정 변동을 분리해야 한다. |
| Starlink 광학 가공 [J05,J06] | 정밀 광학 가공 및 부품 공급 개발 | 제조된 광학 부품의 물리 특성과 기능 결과는 다르다. |
| Starmind 광학 제조 [J07] | 광 트랜시버 제조 및 자동화 품질 | 개발품과 반복 양산의 증거를 구분해야 한다. |
| 태양전지 소재 평가 [J08] | I-V, PL/EL, 수명 및 광학 계측 | 단일 효율값보다 측정 조건과 분포가 중요하다. |
| 소재 시뮬레이션 [J09] | 자체 다중물리 제조 모델의 개발 | 모델의 계산 성공과 실물 검증은 다르다. |
| 공급업체 품질 [J10] | APQP·PPAP·FAIR·PFMEA·8D 등의 전문 역량 | 설계 변경·공급 변경·검사의 증거를 연결해야 한다. |

이 자료에서 특히 주목할 점은 Starlink 소비자 단말의 기계 부품 계측을 담당하는 공개 직무가 기하공차와 GR&R, 공정능력 지표뿐 아니라 AI 영상 검사 및 데이터 추세 분석을 함께 요구한다는 것이다. 다만 도입 효과의 정량 성과나 실제 생산 라인의 구성은 공개 자료로 확인되지 않았다.

~~~mermaid
flowchart LR
  A[제품 요구 및 소재 정의] --> B[공급품과 제조]
  B --> C[정밀 가공 및 조립]
  C --> D[물리 특성 및 치수 계측]
  D --> E[제품 기능과 품질 증거]
  E --> F[제조·설계·공급업체 리뷰]
  F --> A
  G[측정 시스템 평가] --> D
  H[형상 및 자재 이력] --> F
~~~

# Part I. 재료과학과 제조의 근거

## 1. Materials & Processes 조직의 역할

재료 엔지니어링은 재료의 종류를 선택하는 업무에 그치지 않는다. 소재의 구조, 공정 이력, 계면과 조립 결과, 물성, 실제 제품 성과가 서로 연결되는지를 검토한다. J01·J02에서 확인한 금속 재료와 공급 품질의 업무도 이러한 구조를 보여 준다.

| 계층 | 필요한 공학 정보 | 구분해야 할 증거 |
|---|---|---|
| Chemistry | 재료의 화학적 구성 | 공급 성적서와 독립 물성 시험 |
| Microstructure | 결정립·상·조직 | 실제 물성에 영향을 주는 구조 |
| Process history | 가공·열 이력 및 개정 | 다른 제조 로트의 적용 가능성 |
| Interface | 소재와 다른 재료 사이의 연결 | 조립체 수준의 특성 |
| Properties | 기계·전기·열 및 표면 특성 | 해당 측정 환경과 단위 |
| Field quality | 실제 고객 환경에서의 제품 상태 | 제품별 관측과 조사 |

공개 직무는 이러한 업무가 존재한다는 근거다. Starlink 단말 또는 위성의 정확한 합금 등급, 부품별 허용치, 제조 과정 및 내부 재료 데이터베이스는 확인되지 않았다.

## 2. 알루미늄·스테인리스강·폴리머·유리의 일반적 물성 비교

| 소재 범주 | 일반적으로 중요한 특성 | 검토 대상 |
|---|---|---|
| Aluminum alloy | 질량 대비 물성과 열·전기 특성 | 합금 및 상태, 표면, 환경 |
| Stainless steel | 내식성·기계 특성 | 구체적 합금·환경·표면 상태 |
| Copper-based material | 전기 및 열 전달 | 접촉·표면·전기화학 환경 |
| Polymer | 낮은 밀도, 절연, 유연한 설계 | 온도·습기·시간 의존성 |
| Ceramic | 경도, 전기 절연 및 열 특성 | 취성, 결함, 형상 |
| Optical glass | 광 투과·굴절 관련 특성 | 광학 품질·표면·응력 |

특정 소재가 모든 특성에서 우월하지 않다. 같은 소재 이름이라도 열처리 상태, 조성, 로트, 시험 방향과 온도 등에서 차이가 발생할 수 있다. 공개 자료 없이 특정 SpaceX 제품의 실제 부품 재료를 추정하지 않는다.

## 3. 미세조직과 물성의 관계

| 재료과학 용어 | 의미 |
|---|---|
| Crystal lattice | 원자가 규칙적인 구조를 형성하는 상태 |
| Grain | 비슷한 결정 방향을 공유하는 영역 |
| Grain boundary | 결정립 사이의 경계 |
| Phase | 구성과 구조가 구별되는 재료의 상태 |
| Inclusion | 재료 내부의 이물 또는 다른 성분 |
| Dislocation | 결정의 선 결함 |
| Porosity | 내부 빈 공간과 관련된 특성 |
| Residual stress | 외부 하중 없이 재료 내부에 남은 응력 |

재료의 미세조직을 관측한 사진은 물성의 설명 근거가 될 수 있지만, 사진 한 장만으로 전체 로트의 분포 또는 제품 수명을 판단하기 어렵다. NIST의 전자 재료 특성 평가 연구 [S01]는 원자 구조·결정상·결함·변형·오염 관측이 서로 다른 측정 과제임을 설명한다.

~~~mermaid
flowchart LR
  C[화학 및 결정 구조] --> M[미세조직]
  P[제조 이력] --> M
  M --> V[재료 특성]
  I[접합 및 표면] --> V
  V --> O[실제 제품의 기능과 신뢰성]
  O --> R[관측·분석·검증]
~~~

## 4. 성형·가공·접합의 분류

SpaceX의 공개 자료 [J01,J02,J03,J10]에서 제조와 재료 접합의 전문 업무가 확인된다. 아래는 일반 제조 기술의 물리적 분류이며 특정 우주선 제작 방법이 아니다.

| 제조 방식 | 개념 |
|---|---|
| Casting | 재료를 형상에 맞게 성형하는 주조 공정 범주 |
| Forging | 소성 변형을 이용한 형상 제조 범주 |
| Rolling | 롤을 이용한 소재 가공 범주 |
| Machining | 필요한 형상을 얻기 위해 재료를 제거하는 가공 |
| Welding | 접합부의 재료 결합을 만드는 공정 |
| Brazing | 모재와 별도의 용가재를 이용하는 금속 접합 범주 |
| Soldering | 전자제품 등에서 사용되는 접합 범주 |
| Diffusion bonding | 확산과 관련된 고상 접합 범주 |
| Sintering | 분말 입자 사이의 결합을 형성하는 공정 범주 |

같은 형상의 제품도 제조 이력에 따라 조직·표면·치수·결함 분포가 달라질 수 있다. 특정 공정을 선택하면 품질이 보장된다고 단정하지 않는다. 실제 공정 조건이나 조합의 최적화는 다루지 않는다.

## 5. 접합부와 모재의 평가 범위

| 관측 영역 | 일반적인 검토 내용 |
|---|---|
| Base material | 기존 소재와 해당 로트의 물성 |
| Joint/interface | 접합된 영역의 물리적·전기적 특성 |
| Surface | 표면 결함 또는 환경 영향 |
| Adjacent material | 접합 과정으로 영향을 받은 주변부 |
| Assembled article | 조립 후 기능 및 적합성 |
| Lot evidence | 개체·로트·공정 이력의 추적 |

예를 들어 일반 데스크톱 전자제품의 금속 연결부에서 외관이 정상이라고 해서 모든 전기·기계 특성이 정상이라는 뜻은 아니다. 서로 다른 측정 결과와 환경의 적용 범위를 검토해야 한다.

## 6. 기계적 특성 평가의 종류

| 특성 | 물리적 의미 |
|---|---|
| Elastic modulus | 탄성 영역의 응력과 변형률 관계 |
| Yield strength | 규정된 소성 변형에 관한 응력 특성 |
| Tensile strength | 인장 시험에서 평가하는 최대 공학적 응력 |
| Elongation | 시편의 변형 능력과 관련된 측정량 |
| Hardness | 정의된 시험에서 국부 변형 등에 저항하는 정도 |
| Toughness | 에너지 흡수 또는 파괴 저항과 관련된 성질 |
| Fatigue | 반복 하중과 시간에 따라 발생하는 손상 |
| Creep | 시간 의존적인 변형 |

서로 다른 시험 방식, 단위와 시편 조건을 혼합하면 안 된다. 예를 들어 경도 하나로 피로 수명이나 파괴 인성을 유일하게 결정할 수 없다. 실제 우주 구조 설계용 재료 허용값은 이 보고서에서 도출하지 않는다.

## 7. Tribology, 부식 및 표면공학

제품의 재료가 직접 접촉하거나 다른 환경에 노출되면 표면과 계면의 상태가 기능에 영향을 줄 수 있다.

| 개념 | 설명 |
|---|---|
| Friction | 서로 접촉한 물체의 상대 운동에 대한 저항 |
| Wear | 접촉·환경 등에 의해 발생하는 표면 손상 및 재료 손실 |
| Corrosion | 화학·전기화학적 환경에 따른 재료 변화 |
| Galvanic corrosion | 서로 다른 재료와 전기화학 환경의 결합으로 인한 부식 |
| Coating | 재료 표면에 부가 기능을 제공하는 층 |
| Surface texture | 표면의 거칠기·파상도·형상 관련 특징 |

전자제품 외장의 수명은 모재 물성뿐 아니라 표면, 조립, 사용자 환경과 관리에 영향을 받는다. 표면 처리의 이름만으로 내구성을 평가하지 않는다.

## 8. 원인 분석과 Fractography

[J01]은 재료 파면 및 미세조직 관측과 여러 분석 기술을 품질 문제 조사에 사용하는 업무를 명시한다.

~~~mermaid
flowchart TD
  A[관측된 품질 이상] --> B[대상 식별 및 기존 기록 확인]
  B --> C[관측 사실과 가설의 분리]
  C --> D[재료·표면·조립 증거의 비교]
  D --> E[독립 근거의 검토]
  E --> F[결론·불확실성·후속 확인 사항]
~~~

| 자료 | 해석에 필요한 질문 |
|---|---|
| 파면 및 외관 이미지 | 대표성이 있는가? 배율·위치·출처를 아는가? |
| 물성 시험 | 시험과 기준이 일치하는가? |
| 로트 및 이력 | 해당 제품의 변경과 연결되는가? |
| 비교 자료 | 정상군과 이상군의 조건이 유사한가? |
| 결론 | 관측된 사실과 설명 가능한 가설이 분리되어 있는가? |

실제 회사의 비공개 결함, 사고 원인, 소재별 실패 한계 또는 시정조치를 추정하지 않는다.

# Part II. 재료 분석 장비 및 비파괴 평가

## 9. SEM, EDS, XRD의 측정 대상

NIST의 공개 특성 평가 프로그램 [S01–S03] 및 SpaceX의 J01·J02를 바탕으로 장비 간 차이를 정리했다.

| 기술 | 영문 | 주요 관측 대상 |
|---|---|---|
| OM | Optical Microscopy | 가시광 기반의 표면·조직 이미지 |
| SEM | Scanning Electron Microscopy | 전자빔을 이용한 미세 형상 및 신호 |
| EDS | Energy Dispersive X-ray Spectroscopy | 특성 X선을 이용한 원소 관련 정보 |
| XRD | X-ray Diffraction | 결정 구조·상 및 회절 정보 |
| EBSD | Electron Backscatter Diffraction | 결정 방향 및 결정 관련 미세조직 정보 |
| FTIR | Fourier Transform Infrared Spectroscopy | 적외선 흡수에 관한 분자 결합 정보 |
| XPS | X-ray Photoelectron Spectroscopy | 표면 화학 및 결합 상태 관련 정보 |
| AFM | Atomic Force Microscopy | 미세 표면 형상 및 관련 특성 |

SEM에서 관측한 형상이 곧 조성을 나타내는 것은 아니다. EDS도 분석 영역 및 검출 조건의 영향을 받는다. XRD는 회절 정보를 제공하고, 특정 표면의 화학 상태를 XPS와 같은 방식으로 측정하는 기술은 아니다.

## 10. 재료 분석 데이터의 검증

| 주의 항목 | 의미 |
|---|---|
| Spatial resolution | 실제 공간에서 구분 가능한 크기 |
| Sampling area | 측정이 대표하는 물리 영역 |
| Detection limit | 관측 가능한 농도·신호의 제한 |
| Background | 신호의 배경 성분 |
| Preparation artifact | 시료 준비에서 발생한 비대표적 변화 |
| Calibration | 기준과 측정의 비교 |
| Instrument settings | 결과 해석에 필요한 장비 조건 |
| Correlative analysis | 여러 측정 방식의 동일 대상 정보 연결 |

원소가 검출되지 않았다는 결과는 그 원소가 완전히 없다는 보장이 아니다. 특정 시료에 있는 현상을 대규모 제품 전체의 특징으로 확대하지 않는다.

## 11. NDE와 NDT: 비파괴 평가 및 검사

비파괴 평가(NDE) 및 비파괴 검사(NDT)는 대상의 물리적 상태를 파괴하지 않고 관측하는 다양한 방법을 가리킨다. NASA-STD-5009C 공식 카탈로그는 파괴 관리 및 정량적 검출 가능성 증명이 요구되는 특정 NASA 금속 부품·시스템을 다룬다 [S04].

| 방법 | 일반적 관측 원리 | 정보의 한계 |
|---|---|---|
| Visual inspection | 시각 또는 영상 관측 | 가려진 내부 특징은 확인하기 어려움 |
| Ultrasonic | 음파의 전달 및 반사 관련 정보 | 재료·형상·계측 환경의 영향 |
| Radiography | 투과 영상의 차이 | 영상의 중첩과 관측 제한 |
| CT | 단면 영상의 재구성 | 분해능·재구성 및 재료 특성의 영향 |
| Eddy current | 도전성 소재의 전자기적 응답 | 재료와 형상의 영향 |
| Thermography | 표면 온도 분포 | 환경 및 신호 해석의 제약 |

NASA 표준의 카탈로그 범위는 생산 중 공정 관리를 위한 NDE 및 손상 허용 복합재 NDE를 제외한다고 명시한다. 실제 적용 규정과 요구사항은 별도로 확인해야 하며 본 문서에서 우주 비행용 검사 절차나 합격 한계, 검출 확률의 설계 조건을 제공하지 않는다.

## 12. 검출 성능과 의사결정의 구분

| 용어 | 의미 |
|---|---|
| Detectability | 해당 관측에서 특징을 구별할 수 있는 정도 |
| False positive | 없는 특징을 있다고 분류 |
| False negative | 있는 특징을 없다고 분류 |
| Repeatability | 같은 조건의 반복 관측 산포 |
| Verification | 요구에 대한 확인 |
| Qualification | 정해진 적용 조건에 대한 적합성 근거 |

검출되지 않았다는 기록과 결함이 존재하지 않는다는 명제는 다르다. 다른 측정 시스템 또는 다른 제품의 검출 성능을 직접 전이할 수 없다. Part VI에서는 위험성이 없는 일반 사무용 포장재의 가상 영상 분류 데이터만을 이용해 이러한 개념을 연습한다.

# Part III. 적층 제조, 가공 모델 및 표준

## 13. Additive manufacturing의 공학적 분류

적층 제조는 재료를 층 또는 단계별로 추가하여 제품 형상을 형성하는 제조 기술 범주다. NIST의 Measurement Science for Additive Manufacturing [S05]는 제조 변동, 정확도, 표면 품질 및 물성의 일관성을 중요한 연구 과제로 설명한다.

| 기술 범주 | 일반 개념 |
|---|---|
| Material extrusion | 재료 압출에 의한 적층 |
| Vat photopolymerization | 광반응 수지의 경화를 활용하는 제조 |
| Powder bed fusion | 분말층의 결합·융합을 이용하는 기술 범주 |
| Binder jetting | 결합제를 활용하는 분말 제조 범주 |
| Directed energy deposition | 에너지와 재료 공급을 결합하는 적층 기술 범주 |

본 절은 범용 제조 기술을 이해하기 위한 분류다. SpaceX의 특정 부품, 재료·공정 설정, 실제 제조 파일이나 제조 방법을 제공하지 않는다. 사용 분야에 따라 제조 및 품질 평가 요구가 달라진다.

## 14. NASA-STD-6030 — 2026년 재확인된 적층 제조 표준

NASA 공식 표준 카탈로그 [S06]에 따르면 NASA-STD-6030은 2021-04-21 발행된 baseline 문서이며 2026-04-03 재확인되었다. NASA의 우주 프로그램 비행 하드웨어에 사용되는 적층 제조의 설계·제작·시험 범위를 설명한다. 카탈로그상 NASA mandatory standard로 분류되지는 않지만 실제 사업의 계약과 적용 요구는 별도 판단 대상이다.

| 표준 | 공식 카탈로그 범위 | 해석상 주의점 |
|---|---|---|
| NASA-STD-6030 | NASA 우주 프로그램의 AM 관련 하드웨어 | 모든 3D 프린팅 제품에 동일하게 적용되는 보편 규정이 아님 |
| NASA-STD-5009C | 특정 파괴 중요 금속 하드웨어의 NDE | 공정 모니터링의 모든 NDE를 포괄하지 않음 |

두 표준의 HTML 카탈로그와 범위 설명만 검토했으며 PDF 전문의 조항별 시험·합격 요건을 분석하거나 실제 제품을 인증한 것은 아니다.

## 15. NIST의 제조 계측 연구 AMMT

NIST는 AMMT(Additive Manufacturing Metrology Testbed)를 공개 연구 플랫폼으로 소개한다 [S07]. 핵심은 제조 중 얻는 관측값의 물리적 의미와 추적성, 데이터 해석을 연구하는 것이다.

| 개념 | 일반적인 연구 질문 |
|---|---|
| In-process observation | 공정 중 무엇을 관측했는가? |
| Post-process inspection | 완성품의 실제 관측 자료가 있는가? |
| Model validation | 모델의 결과가 독립된 실측 근거와 일치하는가? |
| Traceability | 데이터를 생성한 장비와 재료 및 이력이 기록되어 있는가? |
| Measurement uncertainty | 관측값의 불확실성을 해석할 수 있는가? |

제조 중 관측 신호와 최종 품질 사이의 관계가 검증되기 전에는 신호 하나만으로 완성품의 적합성을 판정할 수 없다.

## 16. 제조 시뮬레이션과 AI

SpaceX의 공개 Simulation Software Engineer 직무 [J09]는 사내 다중물리 모델이 주조 분야를 지원하고, 다른 제조 분야로 확장할 개발 방향을 설명한다. 공개 공고가 모델의 검증 성적 또는 실제 성과 수치를 제공하는 것은 아니다.

~~~mermaid
flowchart LR
  A[공개 또는 일반 제조 관측] --> M[개념 및 수학 모델]
  M --> C[계산 결과]
  A --> E[독립 검증 자료]
  C --> V[모델과 관측의 비교]
  E --> V
  V --> R[적용 범위와 제한 검토]
~~~

| 기술적 구분 | 의미 |
|---|---|
| Code verification | 계산이 의도한 모델을 구현하는지 확인 |
| Model validation | 모델이 정의한 목적의 현실 관측에 적합한지 검토 |
| Calibration | 관측과 비교해 모델 파라미터를 평가하는 활동 |
| Independent validation set | 개발에 사용하지 않은 비교 자료 |
| Extrapolation | 관측 범위를 넘어선 추정 |
| Surrogate model | 일부 복잡한 계산을 대체하는 근사 모델 |

이 자료는 실제 SpaceX의 모델 구현, 공정 최적화 값 또는 부품 설계에 적용 가능한 방법을 제공하지 않는다. 일반 제품의 품질 데이터 분석과 비교 연구에 적용할 수 있는 개념만 다룬다.

# Part IV. 정밀 광학, 기계 계측 및 소비자 단말

## 17. Diamond turning과 정밀 광학 가공

Starlink의 Diamond Turning Technician 공고 [J05]는 광학 부품의 정밀 가공 및 형상 계측 업무를 소개한다. 가공 기술 자체의 이름을 확인했을 뿐 실제 부품의 형상, 공차 및 제조 조건은 확인하지 않았다.

| 기술 | 개념 |
|---|---|
| Precision machining | 정밀 형상 및 치수를 목표로 하는 가공 |
| Diamond turning | 다이아몬드 공구를 사용하는 초정밀 절삭 기술 범주 |
| Lapping | 표면 형상이나 품질을 개선하는 연마 계열 공정 |
| Polishing | 표면 품질을 개선하는 공정 범주 |
| Form | 전체 표면의 기하학적 형상 |
| Waviness | 비교적 긴 공간 규모의 표면 변화 |
| Roughness | 비교적 짧은 공간 규모의 표면 변화 |

표면 거칠기가 낮다고 전체 형상 오차도 반드시 작은 것은 아니다. 실제 광학 성능은 형상·표면·재료·조립 및 환경의 종합적인 결과다.

## 18. CMM, OMM, 간섭계, 표면 형상 측정기

NIST의 공개 계측 시설 [S08–S11] 및 Starlink의 기계 계측 직무 [J04,J05]를 기반으로 다음을 비교한다.

| 장비 | 측정 또는 평가 대상 |
|---|---|
| CMM (Coordinate Measuring Machine) | 좌표와 기하 형상 |
| OMM (Optical Measurement Machine) | 광학 방식의 치수·형상 관측 |
| Interferometer | 파동 간섭을 활용한 거리 및 표면 정보 |
| Stylus profilometer | 접촉식 표면 프로파일 |
| Optical profilometer | 비접촉식 표면 높이·형상 정보 |
| AFM | 미세 영역의 표면 및 나노 구조 정보 |
| Laser tracker | 큰 공간의 좌표 측정 관련 장치 |

계측기의 표시 분해능과 측정 불확실성은 다르다. NIST의 특정 시설에서 공개한 측정 분해능을 SpaceX 제조 현장의 장비 능력으로 사용하지 않는다.

## 19. GD&T와 기준(Datum)의 역할

[J04]는 기계 계측과 기하치수공차(GD&T)의 해석 능력을 요구한다. GD&T는 제품의 기하학적 특성과 기준에 대한 요구사항을 표현하는 체계다.

| 분류 | 일반적인 의미 |
|---|---|
| Size | 치수 범위 |
| Flatness | 표면의 평탄한 정도 |
| Straightness | 선 또는 축의 직선 특성 |
| Parallelism | 기준과 평행한 특성 |
| Perpendicularity | 기준에 대한 직각 특성 |
| Position | 정의된 위치의 기하 특성 |
| Profile | 정의된 선·면 형상의 특성 |
| Datum | 기하학적 관계의 기준 |

일반 사무용 제품의 덮개 치수가 맞더라도 다른 부품과의 형상적 호환성이 자동으로 보장되는 것은 아니다. 실제 SpaceX 기계 도면, 공차 배분, 광학 조립·정렬 방법은 미확인이다.

## 20. 광학 트랜시버 제조와 제품화

SpaceX의 광학 제조 및 공급업체 공고 [J06,J07]는 광 트랜시버 제조의 생산량·수율·정밀 조립 및 검사 자동화에 관한 전문 업무를 소개한다.

~~~mermaid
flowchart LR
  A[광학 소자 및 전자 부품] --> B[일반 광전자 조립 제품]
  B --> C[형상·표면의 관측]
  B --> D[전기·광학 특성 평가]
  C --> E[제품 품질 기록]
  D --> E
  E --> F[생산 및 공급업체 리뷰]
~~~

| 기능 범주 | 개념 |
|---|---|
| Optics | 빛의 전달 및 변화와 관련된 소자 |
| Optomechanics | 광학 부품과 기계 구조의 상호 관계 |
| Photonics | 광 신호의 생성·변환·전달 관련 기술 |
| Photodetector | 광 신호에 대한 전기적 응답 소자 |
| Optical power | 광 에너지의 시간당 전달량 |
| Packaging | 환경과 전기·광학·기계 인터페이스에 관계된 제품 구조 |

실제 통신망이나 위성 장치의 광학 회로·링크 설계·광학 정렬 방법·운용 조건을 도출하지 않는다. 공개 직무가 보여주는 것은 제조 개발과 품질 업무의 존재다.

## 21. 오염·재료 방출 및 광학 품질

NASA Goddard의 Outgassing Database [S12]는 진공에서 재료의 질량 감소와 응축 가능한 방출 물질을 관측하는 ASTM E595 관련 자료를 소개한다.

| 개념 | 의미 |
|---|---|
| Particulate contamination | 입자 형태의 오염 |
| Molecular contamination | 분자 형태의 오염 |
| Outgassing | 재료에서 기체 성분이 방출되는 현상 |
| TML | 시험에서의 총 질량 감소 관련 지표 |
| CVCM | 수집된 휘발성 응축 가능 물질 관련 지표 |
| Cleanliness evidence | 적용되는 청정도 요구와 관측 기록 |

공개 데이터베이스의 특정 소재가 실제 SpaceX 제품의 승인 재료라는 주장은 하지 않는다. 구체적인 청정도 한계, 진공 전처리, 광학 부품 제조 조건을 제공하지 않는다.

## 22. 측정 시스템 평가(MSA)와 GR&R

NIST의 Gauge R&R 개요 [S13]는 반복성, 재현성, 안정성 및 편향을 평가할 필요성을 설명한다.

| 구분 | 무엇을 평가하는가? |
|---|---|
| Repeatability | 같은 조건에서 반복 측정의 변동 |
| Reproducibility | 서로 다른 작업자·장비 등 관련 조건에서의 변동 |
| Bias | 기준과 측정 결과 사이의 체계적 차이 |
| Linearity | 측정 범위에 따른 편향 특성 |
| Stability | 시간이 흐르면서 측정 성능이 유지되는 정도 |
| Resolution | 측정 시스템에서 구별하는 수준 |

예를 들어 제품마다 측정한 치수의 차이가 큰 경우, 실제 제품의 차이와 측정 시스템의 변동이 합쳐진 결과일 수 있다. 교차형 GR&R 등 정식 연구는 부품·작업자·반복 및 통계 설계에 따라 수행된다. 가상 단순 평균이나 범위만으로 정식 GR&R 값을 계산했다고 주장하지 않는다.

# Part V. 태양전지 특성 평가 및 공급망

## 23. SpaceX의 자체 태양전지 특성 평가

J08은 자체 개발 또는 제조되는 웨이퍼·태양전지의 전기·광학·재료 관측과 계측 장비 관리 업무를 공개적으로 명시한다. 미국 에너지부(DOE)와 National Laboratory of the Rockies(NLR, 공식 사이트 표기)의 기술 자료 [S14–S16]를 대조하였다.

| 특성 평가 | 일반적 관측량 |
|---|---|
| Current–Voltage (I-V) | 전류와 전압 사이의 관계 |
| Photoluminescence (PL) | 광 여기 후의 발광 |
| Electroluminescence (EL) | 전기 여기 후의 발광 |
| Carrier lifetime | 특정 조건에서의 캐리어 수명 관련 특성 |
| Reflectance | 입사광에 대한 반사 특성 |
| Optical microscopy | 표면·구조 이미지 |
| Material characterization | 재료의 구조 및 광전 특성 |

공개 직무는 실제 개발 업무의 근거이며 개별 태양전지의 재료 구조·공정·효율·양산 수율은 확인되지 않는다. 교육 자료의 지상 태양전지 특성을 우주 위성의 전력 또는 운용 능력으로 확장하지 않는다.

## 24. PL과 EL 영상의 차이

PL은 광에 의해 여기된 반도체의 발광을 관측한다. EL은 전기적 여기와 관련된 발광을 관측한다. NLR의 공개 설명 [S15]은 두 방법이 재료 품질을 파악하는 데 도움이 되지만 EL은 전기적 주입과 연결부 저항 등의 영향도 받을 수 있다고 설명한다.

| 비교 | PL | EL |
|---|---|---|
| 일반적인 여기 방식 | 광학적 | 전기적 |
| 주요 활용 | 재료 품질 및 공간적 분포 관측 | 전자 장치 및 연결 관련 특성 관측 |
| 영상의 한계 | 광학 조건 및 교정의 영향 | 주입 조건·전기 연결 및 교정의 영향 |
| 해석 | 단일 밝기값을 절대 물성으로 단정하지 않음 | 단일 어두운 영역을 특정 결함으로 단정하지 않음 |

광학 영상과 전기적 관측은 서로 보완할 수 있다. 영상의 밝기와 실제 성능 사이의 관계는 대상·시험 조건·교정 및 모델을 통해 확인해야 한다.

## 25. I-V 측정과 태양전지 성능 지표

DOE의 일반 PV 기술 설명 [S14]을 바탕으로, 지상 교육용 소형 태양전지에 관한 기본적인 성능 지표를 구분한다.

| 지표 | 정의 |
|---|---|
| Voc | 전류가 0일 때의 개방회로 전압 |
| Isc | 전압이 0일 때의 단락 전류 |
| P | 관측점의 전압×전류 |
| Pmax | 정해진 관측 또는 평가에서의 최대 전력 |
| Fill factor | 최대 전력과 Voc×Isc의 비 |
| Conversion efficiency | 전기 출력과 입사 광전력의 비 |

실제 특성은 광 스펙트럼·온도·관측 조건과 측정 불확실성의 영향을 받는다. Part VI의 실행 예제는 가상 지상 교실용 자료에서 이미 주어진 관측점들의 산술만 수행하며, 태양전지나 위성의 설계·제조·전력계통 최적화 모델이 아니다.

## 26. 재료 공급 및 품질 관리

SpaceX의 재료·정밀 기계 공급업체 공개 직무 [J02,J04,J10]에서는 공급사 선정, 품질과 생산 능력, 소재 및 검사 관련 증거를 관리하는 업무를 확인할 수 있다.

| 약어 | 뜻 | 일반 목적 |
|---|---|---|
| APQP | Advanced Product Quality Planning | 제품 개발과 제조 품질 계획 |
| PPAP | Production Part Approval Process | 관련 생산 부품과 공정의 승인 증거 |
| FAIR | First Article Inspection Report | 초도품의 도면 및 요구사항 확인 기록 |
| DFMEA | Design Failure Mode and Effects Analysis | 설계에 관한 위험 분석 |
| PFMEA | Process Failure Mode and Effects Analysis | 공정에 관한 위험 분석 |
| 8D | Eight Disciplines | 구조화된 문제 해결 방법 |
| MSA | Measurement System Analysis | 측정 시스템에 관한 분석 |
| SPC | Statistical Process Control | 통계적 공정 상태 관측 |

APQP/PPAP와 FAIR의 목적은 다르며, 한 가지 문서만 존재한다고 제품의 전체 자격이 확보되었다고 단정할 수 없다. 실제 SpaceX 공급업체 승인 절차 및 기준은 확인하지 않았다.

## 27. 공급업체 변경 및 제조 품질의 데이터 추적

~~~mermaid
flowchart TB
  A[자재 및 공급처 정보] --> B[로트와 제품 ID]
  C[승인된 제품 개정] --> B
  B --> D[공정 및 검사 기록]
  D --> E[품질 결과와 제한]
  E --> F[변경 영향 및 독립 리뷰]
~~~

| 필드 | 역할 |
|---|---|
| Supplier ID | 공급처의 식별 |
| Material lot | 해당 재료의 로트 |
| Product revision | 제품 및 사양의 개정 |
| Inspection revision | 검사 방법의 개정 |
| Measurement record | 측정 조건과 결과 |
| Nonconformance | 관측된 부적합 |
| Disposition | 판단 기록 및 근거 |
| Change history | 변경의 범위와 시점 |

공급업체 변경 후 기존 품질 수치가 그대로 적용된다는 가정을 하지 않는다. 추적성이 확보되어야 어떤 제품과 어떤 자료가 관련되는지 독립적으로 검토할 수 있다.

# Part VI. 통계적 제조·AI 품질 분석 실습

## 28. SPC, Cp 및 Cpk의 차이

NIST의 공정능력 및 안정성 설명 [S17,S18]에서 중요한 전제는 공정의 통계적 안정성이다. 일반적인 정규분포 기반 모델에서 Cp는 규격 폭을 공정 산포와 비교하고, Cpk는 평균의 치우침을 함께 고려한다.

- Cp = (USL − LSL)/(6s)
- Cpk = min[(USL − x̄)/(3s), (x̄ − LSL)/(3s)]

여기서 s는 표본 표준편차이고 LSL/USL은 규격의 하한/상한이다. 관리한계와 고객 규격한계는 서로 다르다. 표본이 작거나 시계열 안정성·분포를 확인하지 않았다면 지표의 계산은 가능하더라도 공정의 양산 능력 또는 불량률 예측으로 해석해서는 안 된다.

[H] 가상의 책상용 플라스틱 수납함 10개의 너비를 µm 단위로 기록한다. 실제 제품에 적용할 제조 공정값이 아니라 산술 이해를 위한 예시다.

| 입력 | 값 |
|---|---|
| 가상 측정값 (µm) | 49,940; 49,960; 49,980; 50,000; 50,020; 50,040; 50,060; 50,080; 50,100; 50,120 |
| 가상 규격 하한 | 49,800 µm |
| 가상 규격 상한 | 50,200 µm |
| 평균 | 50,030 µm |
| 표본 표준편차 | 약 60.553 µm |
| 표본 Cp | 약 1.1010 |
| 표본 Cpk | 약 0.9358 |
| 관측된 규격 밖 값 | 0개 |

관측값의 정렬은 실제 시간 순서를 제공하지 않는다. 표본 10개가 안정적인 공정임을 입증하지 못한다. 규격 밖 값이 없다는 관측도 미래 제품의 불량률이 0임을 뜻하지 않는다.

## 29. DOE: 상호작용까지 살펴야 하는 이유

NIST의 DOE 개요 [S19]는 사전에 연구 목표, 요인, 관측 변수를 정의하는 방법의 중요성을 설명한다.

[H] 사무용 인쇄 라벨의 가독성에 관한 가상 2×2 균형 실험이다. A는 글자 크기, B는 명암 대비의 낮음(-1)과 높음(+1) 조건이다. 실제 제조·광학 장치의 공정 설정과는 무관하다.

| 글자 크기 A | 명암 대비 B | 가상 점수 | 평균 |
|---:|---:|---|---:|
| -1 | -1 | 55, 57 | 56 |
| +1 | -1 | 65, 67 | 66 |
| -1 | +1 | 71, 73 | 72 |
| +1 | +1 | 89, 91 | 90 |

- A의 평균 효과: +14점.
- B의 평균 효과: +20점.
- A×B 상호작용 효과: +4점(정규화된 2수준 factorial contrast).
- 전체 평균: 71점.

이는 가상 숫자의 요인별 산술이다. 실험 순서의 무작위화·독립성·분산·반복·통계적 유의성을 실제로 검증하지 않았다. 데이터를 사용한 원인 추론이나 공정 최적화 결과가 아니다.

## 30. AI 영상 검사: 정확도 하나로 판단하면 안 되는 이유

J04는 AI 기반 계측과 검사 업무를 소개한다. 실제 회사 모델을 확인하거나 실행한 것이 아니다. 다음은 사무용 포장 라벨의 읽기 어려운 이미지 여부를 분류하는 가상 데이터 100개이다.

| 기준 상태 / 모델 판단 | 읽기 어려움으로 분류 | 정상으로 분류 |
|---|---:|---:|
| 실제 읽기 어려움 | TP = 4 | FN = 1 |
| 실제 정상 | FP = 3 | TN = 92 |

| 성능 지표 | 계산 | 결과 |
|---|---|---:|
| Accuracy | (TP+TN)/전체 | 96% |
| Precision | TP/(TP+FP) | 57.14% |
| Recall | TP/(TP+FN) | 80% |
| False positive rate | FP/(FP+TN) | 3.16% |
| 양성 비율 | (TP+FN)/전체 | 5% |

모든 이미지를 정상으로 분류하는 단순 모델도 이 데이터에서는 95%의 정확도를 보일 수 있다. 양성 비율이 낮으면 정확도가 높아도 중요한 사례를 놓칠 수 있다. 실제 영상 검사 모델에서는 표본 대표성, 기준 라벨 품질, 데이터 분리 및 실제 현장 변화가 추가 검토 대상이다. 이 코드는 ML 모델을 훈련하거나 실제 검사에 사용하지 않으며 가상의 분류 건수만 계산한다.

## 31. 가상 지상 태양전지 데이터의 전력·효율 비교

[H] 지상 교실용 소형 PV의 가상 측정 데이터와 입사 광전력 0.5 W를 이용한다. 실제 장비의 측정값이나 설계 데이터가 아니다.

| 전압 (V) | 전류 (A) | 전력 (W) |
|---:|---:|---:|
| 0 | 0.30 | 0 |
| 0.20 | 0.29 | 0.058 |
| 0.40 | 0.26 | 0.104 |
| 0.50 | 0.20 | 0.100 |
| 0.60 | 0 | 0 |

관측점의 가장 큰 전력은 0.104 W이다. 샘플 관측값 기준의 fill factor는 0.104/(0.6×0.3)≈57.78%, 변환 효율 예시는 0.104/0.5=20.8%이다. 연속적인 I-V 곡선에서의 실제 최대전력점, 실제 제품 성능, 우주용 발전 능력은 확인한 것이 아니다.

## 32. 실행 코드와 데이터 품질 검사

[spacex-manufacturing-metrology-lab.mjs](spacex-manufacturing-metrology-lab.mjs)

~~~bash
node spacex-manufacturing-metrology-lab.mjs
~~~

Node.js 18 이상에서 실행 가능한 단일 파일. 외부 라이브러리, 장비 및 네트워크 연결 없음. 아래 네 가지는 오프라인 가상 자료의 계산이며 실제 SpaceX 제조 장비·위성·제품 또는 공정 성능이 아니다.

| 모듈 | 계산 및 검사 |
|---|---|
| sampleCapability | 표본 평균·표준편차·Cp/Cpk, 분모·규격·잘못된 자료 검사 |
| factorial2x2 | 균형 2×2 가상 라벨 실험의 효과, 중복·누락·불균형 확인 |
| classifierMetrics | 가상 분류 혼동행렬, 정확도·정밀도·재현율·분모 검사 |
| sampledPv | 주어진 가상 전기량의 산술, 명시된 끝점 및 유효한 입력 검사 |

### 32.1 실제 실행 결과

파일을 구성한 동일 함수와 데이터를 작성 과정의 V8 JavaScript 환경에서 실행했다. Node.js CLI 별도 실행은 수행하지 않았다.

| 계산 | 실행 결과 |
|---|---:|
| 표본 평균 | 50,030 µm |
| 표본 표준편차 | 60.553007 µm |
| 표본 Cp | 1.100964 |
| 표본 Cpk | 0.935819 |
| DOE 주효과 A | 14 |
| DOE 주효과 B | 20 |
| DOE 교호작용 | 4 |
| 영상 분류 정확도 | 96% |
| 영상 분류 정밀도 | 57.142857% |
| 영상 분류 재현율 | 80% |
| 교육용 PV 관측점 최대 전력 | 0.104 W |
| 교육용 PV 표본 fill factor | 57.777778% |
| 교육용 PV 표본 효율 | 20.8% |
| 코드 자체 시험 | **36 PASS / 0 FAIL** |

검증된 것은 프로그램의 산술과 입력 처리이다. 제조 공정의 능력, 머신러닝 모델의 실제 성능, 태양전지의 실물 성능을 검증한 것이 아니다.

## 33. 기술 책임자의 증거 관리 매트릭스

| 리뷰 대상 | 필요한 증거 | 피해야 할 오류 |
|---|---|---|
| 소재 공급 | 재료 ID·로트·자격 기록 | 동일 재료 이름이면 동일 물성으로 가정 |
| 정밀 가공 | 치수·기하·표면의 관측과 불확실성 | 분해능과 정확도 혼동 |
| 광전자 조립 | 형상·광학 및 전기적 증거 | 단품 특성으로 제품 기능 단정 |
| 공정 모델 | 모델과 독립 관측의 일치 | 시뮬레이션 결과를 실제 실적이라고 보고 |
| 태양전지 | 전기·광학·재료 계측 조건 | 단일 효율로 제품의 수명 추정 |
| AI 품질 | 독립 데이터·분모·오류 분류 | 정확도 하나로 승인 |
| 생산 | 제품·설계·공급처·검사 개정 | 다른 생산 조건의 성과를 혼합 |
| 표준 | 적용 범위와 공식 책임 | 공개 규격 명칭만으로 적합성 주장 |

위 표는 독립 분석자가 정리한 일반 증거 범주다. 실제 비행 하드웨어의 승인 체크리스트나 내부 절차가 아니다.

## 34. Post-Silicon Validation과의 연결

| 재료 및 제조 분석 기술 | 반도체·전자공학 직무에 적용되는 일반 역량 |
|---|---|
| MSA | 계측 도구·프로브·측정 불확실성 구분 |
| CMM 및 광학 계측 | 형상과 전기적 기능 결과를 별도로 평가 |
| SEM/EDS/XRD | 재료 결함 분석과 전기 시험의 연결 |
| DOE | 안전한 교육 환경에서 비교 실험의 설계 이해 |
| Cp/Cpk | 분포·치우침·표본과 공정 안정성 구분 |
| AI 분류 평가 | 잘못된 판정과 데이터 품질의 검토 |
| I-V | 전력량·측정값·제품 사양의 해석 |
| 공급업체 추적 | 실리콘·패키지·보드 개정 및 로트 연결 |

같은 제품이 통계적으로 다른 모집단에서 제조되거나 서로 다른 보드와 소프트웨어로 평가되면 동일한 숫자를 단순 비교할 수 없다. 이는 실리콘 특성 평가부터 생산 검사 및 현장 품질까지 공통적인 데이터 해석 원리이다.

## 35. 공식 출처 및 공개 확인 범위

공개 직무 페이지는 이후 변경되거나 만료될 수 있다. 자료 확인일은 2026-12-29이다. 원문 HTML 및 표준 카탈로그를 참고했으며 PDF 전문, 비공개 제조 기록, 실제 생산 수치, 실물 시험은 검토하지 않았다. 아래의 J와 S 항목은 서로 다른 자료 유형이다.

| ID | 자료 | 확인 범위 |
|---|---|---|
| J01 | [SpaceX Materials Engineer, Metals (Starlink)](https://job-boards.greenhouse.io/spacex/jobs/8795738002) | 금속·접합·분석·공급 품질 |
| J02 | [SpaceX Materials Engineer (Starlink)](https://job-boards.greenhouse.io/spacex/jobs/8675226002) | 소재 공급 및 생산 평가 |
| J03 | [SpaceX Materials Engineer, Metals Joining (Starmind)](https://job-boards.greenhouse.io/spacex/jobs/8944799002) | 컴퓨팅 관련 조립품·접합 기술 업무 |
| J04 | [SpaceX Sr. Supplier Development Engineer, Mechanical Metrology](https://job-boards.greenhouse.io/spacex/jobs/8622760002) | 정밀 소비자 단말 부품·MSA·AI 계측·Cp/Cpk |
| J05 | [SpaceX Diamond Turning Technician (Starlink)](https://job-boards.greenhouse.io/spacex/jobs/8969873002) | 정밀 가공 및 계측 업무 |
| J06 | [SpaceX Manufacturing Engineer, Optics & Optomechanical Systems](https://job-boards.greenhouse.io/spacex/jobs/8979339002) | 광학 공급업체 개발 |
| J07 | [SpaceX Lead Manufacturing Engineer, Mesh Optical (Starmind)](https://job-boards.greenhouse.io/spacex/jobs/8923484002) | 광 트랜시버 제조 및 품질 업무 |
| J08 | [SpaceX Materials R&D Technician, Solar Cell Characterization](https://job-boards.greenhouse.io/spacex/jobs/8753709002) | PL/EL, I-V 등 태양전지 계측 |
| J09 | [SpaceX Software Engineer, Simulation](https://job-boards.greenhouse.io/spacex/jobs/8966378002) | 제조 시뮬레이션 개발 방향 |
| J10 | [SpaceX Supplier Development Engineer, Materials & Metals](https://job-boards.greenhouse.io/spacex/jobs/8815035002) | 공급망 품질 및 전문 품질 용어 |
| S01 | [NIST Electronic Material Characterization](https://www.nist.gov/programs-projects/electronic-material-characterization) | 구조·결함·물성 평가 |
| S02 | [NIST Semiconductors](https://www.nist.gov/mml/mmsd/primary-focus-areas/semiconductors) | 재료 분석 기술 범주 |
| S03 | [NIST Synchrotron X-ray Diffraction](https://www.nist.gov/laboratories/tools-instruments/synchrotron-x-ray-diffraction-xrd) | XRD 개념 |
| S04 | [NASA-STD-5009C 공식 카탈로그](https://standards.nasa.gov/standard/NASA/NASA-STD-5009) | 2023-08-03 표준 범위, 제외 대상 |
| S05 | [NIST Measurement Science for Additive Manufacturing](https://www.nist.gov/programs-projects/measurement-science-additive-manufacturing-program) | 제조 계측의 연구 목표 |
| S06 | [NASA-STD-6030 공식 카탈로그](https://standards.nasa.gov/standard/nasa/nasa-std-6030) | 2021 baseline 및 2026-04-03 재확인 |
| S07 | [NIST Additive Manufacturing Metrology Testbed](https://www.nist.gov/laboratories/tools-instruments/additive-manufacturing-metrology-testbed-ammt) | 계측 연구 시설 |
| S08 | [NIST Advanced Dimensional Measurement Systems](https://www.nist.gov/programs-projects/advanced-dimensional-measurement-systems) | 정밀 계측의 산업적 역할 |
| S09 | [NIST Optical Profilometer](https://www.nist.gov/laboratories/tools-instruments/nanofab-tool-sensofar-optical-profilometer) | 비접촉 표면 계측 |
| S10 | [NIST Stylus Profilometer](https://www.nist.gov/laboratories/tools-instruments/stylus-profilometer) | 접촉 표면 계측 |
| S11 | [NIST Atomic-force microscopy](https://www.nist.gov/programs-projects/atomic-force-microscopy) | 미세 표면 계측 |
| S12 | [NASA GSFC Outgassing Database](https://etd.gsfc.nasa.gov/capabilities/outgassing-database/) | ASTM E595 관련 물질 방출 관측 |
| S13 | [NIST Gauge R&R issues](https://itl.nist.gov/div898/handbook/mpc/section4/mpc41.htm) | 측정 시스템 분석 |
| S14 | [DOE Solar PV Performance and Efficiency Basics](https://www.energy.gov/cmei/systems/solar-photovoltaic-performance-and-efficiency-basics) | 태양전지 일반 성능 및 I-V |
| S15 | [NLR Electro-Optical Imaging](https://nrel.sitefinity.cloud/materials-science/electro-optical-imaging) | PL/EL 개념 |
| S16 | [NLR Electro-Optical Characterization](https://www.nlr.gov/pv/electro-optical-characterization) | 광전 재료 관측 |
| S17 | [NIST What is Process Capability?](https://itl.nist.gov/div898/handbook/pmc/section1/pmc16.htm) | 공정능력의 정의 및 표본 지표 |
| S18 | [NIST Assessing Process Stability](https://www.itl.nist.gov/div898/handbook/ppc/section4/ppc45.htm) | 안정성 전제 |
| S19 | [NIST What is Experimental Design?](https://itl.nist.gov/div898/handbook/pri/section1/pri11.htm) | DOE 일반 연구 방법 |
| S20 | [NIST Factorial effects / Yates Algorithm](https://itl.nist.gov/div898/handbook/eda/section3/eda35i.htm) | 2수준 요인 효과의 통계 개념 |

## 36. 독립 결론

SpaceX의 공개 자료는 정밀 계측, 소재·접합, 광학 제품 제조, 태양전지 평가 및 공급업체 품질 관련 업무의 폭을 보여 준다. 이는 발사체나 위성의 최종 성능만 보는 것보다 기술의 산업화와 품질 증거를 이해하는 데 중요하다.

공정의 수율이 높아 보여도 측정 시스템이 적절하지 않으면 그 결과의 신뢰성을 평가하기 어렵다. AI 검사 모델도 정확도 하나로 비교하면 불균형한 자료의 오류를 놓칠 수 있다. 제품 제원, 생산 검사, 안정성, 고객의 실제 사용은 서로 다른 층위의 증거다.

실제 SpaceX 소재의 조성, 생산 레시피, 정확한 장비·광학 구조, 시험 합격 한계, 실제 태양전지 효율·생산 수율과 비용을 확인하지 못했다. 공개 직무 및 표준의 범위와 독립적인 공학 분석을 구분했다.

[항공우주 기술 목차](README.md) · [독립 오프라인 데이터 실습](spacex-manufacturing-metrology-lab.mjs)
