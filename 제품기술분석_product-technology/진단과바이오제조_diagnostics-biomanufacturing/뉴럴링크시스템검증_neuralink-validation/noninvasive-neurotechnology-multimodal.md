# 차세대 비침습 신경 인터페이스: EEG·OPM-MEG·fNIRS·fUS와 멀티모달 검증

**2026-12-29 KST | Neurotechnology Research Systems Lead 관점의 독립 기술 분석.** [통합 목차](README.md). 기존 [BCI 플랫폼 비교](bci-platforms-neural-information.md), [의료영상](medical-imaging-histology-biocompatibility.md) 및 [공개 벤치마크](open-neural-benchmarks-evaluation.md)에서 다루지 않은 비침습 및 저침습 연구의 물리적 관측과 멀티모달 검증을 설명한다. Neuralink가 이 기술들을 개발·탑재한다고 주장하지 않는다. 의료 적용, 시술, 광·음향·전기 자극 조건은 제공하지 않는다.

## 1. 2026년 현재의 근거와 방향

2026-12-29 확인한 Neuralink 공식 업데이트 [N1]의 가장 최근 게시물은 12월 23일 LINK 첫 참가자 이식 발표다. 회사는 이식형 BCI의 디지털 기기 제어를 연구한다. 별도의 2026년 비침습 BCI 리뷰 [N2]는 새로운 센서와 학습 기술, 보조기기·로봇 연동 연구를 정리한다. 이는 Neuralink의 회사 발표가 아니다.

| 방식 | 관측 물리량 | 시간적 특성 | 주요 제약 |
|---|---|---|---|
| EEG | 두피 전위 | 직접적인 전기생리 신호의 시간 변화 | 공간 혼합, 환경·근육 영향 |
| MEG | 신경 활동 관련 자기장 | 빠른 전기생리 변화 | 약한 자기 신호, 환경 및 역문제 |
| OPM-MEG | 광학적으로 읽는 자기 센서 | MEG의 시간적 정보 | 센서 위치, 배경 자기장, 보정 |
| fNIRS | 근적외선 광학의 혈류 관련 관측 | 혈역학적 시간 반응 | 두피 영향, 깊이·공간 경계 |
| fMRI | 산소화 및 혈류 관련 기능 신호 | 혈역학적 시간 반응 | 장비 및 운동 환경 |
| fUS | 초음파의 혈류 관련 영상 | 직접 전기 기록과 다른 시간 경계 | 음향 접근, 환경 및 연구 단계 |

비침습 여부는 접근 방식의 하나일 뿐이다. 안전성, 착용성, 기능, 사용자별 성능과 평가 환경을 독립적으로 판단해야 한다. fUS 연구는 사람의 두개골을 그대로 통과한 비침습 BCI가 완성됐다는 의미가 아니다.

## 2. EEG의 측정과 역문제

```mermaid
flowchart LR
 A[복수 신경 활동] --> B[공간적으로 혼합된 관측]
 B --> C[센서와 시간 기록]
 C --> D[품질·artifact 평가]
 D --> E[특징 및 분류]
 E --> F[독립 과제 평가]
```

일반 선형 관측 모델 y=Lx+n에서 x는 잠재 신호, L은 관측의 선형 관계, n은 기타 잡음이다. 서로 다른 x가 비슷한 y를 만들 수 있어, 센서 신호만으로 신경원의 위치와 상태를 유일하게 확정할 수 없는 역문제가 존재한다. 실제 생리 모델과 관측은 더 복잡하다.

| EEG 연구 패러다임 | 주요 정보 | 평가할 조건 |
|---|---|---|
| Motor imagery | 움직임을 상상하는 과제와 관련된 관측 | 대상별 성능, 시간 이동 |
| P300 | 사건에 관련된 반응의 차이 | 분류 대상 및 관측 시간 |
| SSVEP | 시각적 주기 자극과 관련된 반응 | 연구 환경, 개인차, 적합성 |
| Cognitive tasks | 정해진 인지 과제에 관련된 관측 | 정답·연구 설계·혼동 요인 |

특정 시각 자극을 만드는 방법이나 인간 대상 실험 조건은 다루지 않는다. 연구 패러다임의 의미를 설명하는 표이며 치료 또는 훈련 지침이 아니다.

## 3. EEG 벤치마크와 알고리즘

MOABB 공식 문서 [N3]는 EEG 연구 데이터와 평가 프레임워크를 제공한다. within-session, cross-session, cross-subject 평가의 질문이 서로 다르다. 확인 시점의 문서는 210개 EEG 데이터셋을 소개한다. 데이터셋 수와 구성은 버전에 따라 달라질 수 있다.

| 분석 계열 | 원리 | 주된 제한 |
|---|---|---|
| Band power | 정의한 주파수 영역의 전력 | 대역과 시간창 의존 |
| CSP | 클래스 간 공간 분산 차이를 활용 | 데이터 누출과 분포 변화 |
| Covariance | 채널 간 공동 변화 표현 | 표본수 및 추정 안정성 |
| Riemannian methods | 공분산 행렬의 기하학을 이용 | 모델 가정 및 표현 |
| LDA | 클래스 간 선형 구별 | 분포 및 공분산 가정 |
| Deep learning | 복잡한 신호 표현 학습 | 자료량·일반화·검증 |

```mermaid
flowchart TD
 A[공개 연구 데이터] --> B[세션·참가자 기준 분할]
 B --> C[학습 자료의 전처리 fit]
 C --> D[모델 선택 및 학습]
 B --> E[동결된 독립 평가 자료]
 D --> F[독립 평가]
 E --> F
 F --> G[참가자별 결과 및 한계]
```

전처리에서 전체 자료의 평균·공분산을 사용한 뒤 train/test를 나누면 평가 정보가 학습에 섞일 수 있다. 공식 데이터셋 또는 참가자 수준 결과가 있다고 사용자 전체의 기능이나 안전성이 입증되는 것은 아니다.

## 4. OPM-MEG의 원리와 새로운 접근성

OPM(Optically Pumped Magnetometer)은 원자 상태와 광학적 상호작용을 이용해 자기장을 관측하는 센서 계열이다. 전통적인 SQUID 기반 MEG와 센서 기술 및 운용 조건이 다르다. OPM이라고 주변 자기장에 영향을 받지 않는 것은 아니다.

Boto et al. Nature 2018 연구 [N4]는 착용형 자기 센서를 이용해 움직임이 있는 상황에서도 신경 전기생리 관련 신호를 측정할 수 있음을 보고했다. 이는 의료용 상용 BCI의 독립 제어 성능이나 일상 환경의 자유로운 운용을 입증한 논문이 아니다.

```mermaid
flowchart LR
 A[자기장 관련 관측] --> B[OPM 센서 응답]
 C[배경 자기장·센서 위치] --> B
 B --> D[광학 및 디지털 측정]
 D --> E[품질·좌표·환경 기록]
 E --> F[신경 정보의 독립 추정]
```

| 검토 항목 | 의미 |
|---|---|
| Sensor sensitivity | 정의된 대역의 자기장 관측 능력 |
| Sensor orientation | 센서 위치 및 방향 |
| Background field | 주변 환경의 자기장 |
| Motion artifact | 움직임과 관측 관계 |
| Coordinate registration | 관측과 대상의 공간 정합 |
| Source reconstruction | 관측에서 잠재 발생원을 추정 |
| Cross-session reproducibility | 반복된 연구 조건에서의 일관성 |

## 5. fNIRS와 OPM-MEG의 멀티모달 융합

Yang et al. NeuroImage 2026년 9월호 연구 [N5]는 OPM-MEG와 동시에 운용 가능한 무광섬유 fNIRS 기술을 소개했다. 두 방식의 결합은 전기생리 관련 자기 정보와 혈역학적 정보를 서로 다른 시간축에서 관찰하는 가능성을 제공한다. 이 논문은 특정 장치의 일상 BCI 제어 또는 임상 효능을 입증한 것이 아니다.

| 계층 | OPM-MEG | fNIRS |
|---|---|---|
| 물리적 관측 | 자기장 | 광학적 흡수 변화 |
| 생리적 해석 | 신경 전기활동 관련 | 혈류·산소화 관련 |
| 주된 환경 변수 | 주변 자기장과 위치 | 광경로·두피·환경 |
| 시간 기준 | 직접 전기생리 관련 변화 | 혈역학적 지연 |
| 결합 시 문제 | 시간 및 공간 정합 | 동일 사건의 다른 반응 |

서로 다른 데이터의 timestamp를 맞췄다고 생리학적 반응 지연이 사라지는 것은 아니다. 모델이 서로 다른 두 신호를 같은 사건으로 어떻게 해석하는지 독립적으로 검증해야 한다.

## 6. Functional Ultrasound의 별도 연구 경계

2024년 Nature Neuroscience 연구 [N6]는 두 마카크 원숭이의 fUS 기록으로 여러 운동 방향에 관한 폐루프 BMI를 연구했다. 최대 8개 방향의 제어를 보고했으며 이전 세션 기록을 활용한 사전학습과 시간 이동의 가능성을 연구했다. 이는 사람이 비침습적으로 일상 기기를 제어했다는 연구가 아니다.

2026년 BME Frontiers 리뷰 [N7]는 fUS 기록과 초음파 기반 개입을 별도로 설명하며, 현재 인간 과제 관련 기록의 근거가 수술로 확보된 음향 접근에 의존한다는 점을 지적한다. 이 차이를 명시해야 한다.

| 기술 질문 | 필요한 근거 |
|---|---|
| 관측 정보 | 혈류 관련 정보와 전기활동의 시간 관계 |
| 음향 접근 | 실제 연구의 침습성 및 장비 조건 |
| 해상도 | 공간·시간 측정의 정의 |
| 제어 성능 | 대상·과제·오류·지연 |
| 장기성 | 다른 날짜에서의 성능과 교정 |
| 임상성 | 승인된 인간 연구와 안전·기능 평가 |

## 7. 멀티모달 기술의 시스템 병목

```mermaid
flowchart LR
 A[센서 A] --> C[시간·품질 기록]
 B[센서 B] --> D[시간·품질 기록]
 C --> E[공통 사건과 좌표의 정의]
 D --> E
 E --> F[독립 평가 가능한 표현]
 F --> G[모달별 기준선과 비교]
```

| 문제 | 검증 방법의 방향 |
|---|---|
| Clock offset | 기준 및 동기 불확실성 |
| Biological lag | 각 모달의 반응 시간 분리 |
| Missing modality | 결측 및 출력 coverage |
| Spatial mismatch | 좌표 정합과 추정 불확실성 |
| Modality dominance | 각 입력을 따로 평가 |
| Dataset leakage | 참가자·세션·시간 분할 |
| Domain shift | 미래 날짜와 다른 환경 |
| User burden | 착용성, 지원, 독립성 |

여러 센서의 입력을 사용하면 평균 성능이 올라갈 수 있지만 결측 상태에서 실제 시스템이 나빠질 수 있다. 단일 센서 기준선, 결측 분포, 각 모달의 품질을 별도로 보고한다.

## 8. 제안 검증 매트릭스

| ID | 검토 영역 | 산출물 |
|---|---|---|
| N01 | 관측 방식 | 물리량·단위 |
| N02 | 접근성 | 실제 침습성 및 환경 |
| N03 | 센서 품질 | 대역·불확실성 |
| N04 | Artifact | 관측 및 제외 근거 |
| N05 | 좌표 | 기준 및 정합 |
| N06 | 시간 | clock 및 생리 반응 |
| N07 | 모델 | 입력·출력·가정 |
| N08 | 데이터 분할 | 독립 세션·참가자 |
| N09 | 전처리 | 학습 경계 |
| N10 | 기준선 | 단일 모달 비교 |
| N11 | 결측 | coverage 및 오류 |
| N12 | 장기성 | 날짜별 성능 |
| N13 | 사용자 부담 | 독립 사용 근거 |
| N14 | 임상성 | 승인된 별도 평가 |
| N15 | 결론 | 연구·제품 주장 구분 |

## 9. 출처

- [N1] [Neuralink official updates](https://neuralink.com/updates/).
- [N2] [A holistic perspective on noninvasive brain–computer interfaces, Trends in Neurosciences, July 2026](https://doi.org/10.1016/j.tins.2026.04.009).
- [N3] [MOABB official documentation](https://moabb.neurotechx.com/docs/) 및 [evaluation results](https://moabb.neurotechx.com/docs/paper_results.html).
- [N4] [Boto et al., wearable MEG, Nature 2018](https://www.nature.com/articles/nature26147).
- [N5] [Yang et al., NeuroImage 2026, PMID 42448255](https://pubmed.ncbi.nlm.nih.gov/42448255/).
- [N6] [Decoding motor plans using a closed-loop ultrasonic brain–machine interface, Nature Neuroscience 2024](https://www.nature.com/articles/s41593-023-01500-7).
- [N7] [Ultrasound Brain–Computer Interfaces for Transcranial Closed-Loop Neuromodulation, 2026](https://doi.org/10.34133/bmef.0312).

공식 페이지 및 공개 논문 초록을 확인했다. 실제 비침습 장치, EEG 데이터셋, 임상 데이터, 환자, 학습 코드, Neuralink의 해당 기술 도입을 검증하지 않았다.
