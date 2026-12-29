# 반도체 물리 고장 분석: X-ray·SAM·SEM/FIB/TEM·증거 보존

**2026-12-29 KST | Product Reliability / Failure Analysis Lead 관점.** [통합 목차](README.md). 기존 제조·RCA 문서를 확장하여 일반 반도체 및 전자산업의 물리 계측 기술과 증거의 한계를 비교한다. 실제 Neuralink 장치나 내부 시험 자료에 접근하지 않았다. 의료용 시료 처리 또는 장치 개조 지침이 아니다.

## 1. 고장 관측과 물리 원인을 구분한다

전기 기능 실패는 요구 불충족의 관측이다. 물리적 근본 원인은 별도의 계측 및 검토로 뒷받침되어야 한다. Neuralink의 공개 Analog IC 공고 [1]는 잡음, 소자 편차, 왜곡, 전력·비용을 고려한 회로 검증을 명시한다. 2024년 회사의 첫 참가자 업데이트 [2]에서는 일부 전극 실의 후퇴에 따라 유효 채널 수가 감소했고 소프트웨어 개선으로 기능을 회복했다고 보고했다. 상세한 물리 고장 분석과 원인 종결의 근거는 공개 확인되지 않았다.

```mermaid
flowchart TD
 A[기능 이상 관측] --> B[시료 상태와 측정 유효성]
 B --> C[비파괴 관측]
 C --> D[복수 원인 가설 및 위치 검토]
 D --> E[승인된 추가 물리 분석]
 E --> F[근거와 반증]
 F --> G[변경·재검증 및 품질 심사]
```

ASM International의 2019년 고장 분석 개요 [3]는 수령 상태의 기록, 비파괴 관측, 결함 위치 확인, 추가 물리 분석을 구분한다. 이는 일반 산업품 분석이며 사람에게 사용 중인 이식 장치에 적용하는 절차가 아니다.

## 2. 비파괴 검사: 관측 물리량의 차이

| 도구 | 원리 | 관측되는 정보 | 주요 제한 |
|---|---|---|---|
| Optical microscopy | 빛의 반사 및 투과 | 표면 형상·변색·균열 | 내부 구조 |
| 2D X-ray | 경로에 따른 X선 감쇠 | 내부 투영 | 깊이 구조 중첩 |
| X-ray CT | 여러 각도의 투영 재구성 | 체적 구조 | 재구성·재료 대비 |
| SAM | 음향 임피던스 차이에 따른 반사 | 내부 계면·박리 후보 | 시편·계면·해상도 |
| IR thermography | 적외선 복사 | 표면 온도 분포 | 방사율·깊이 |
| Lock-in thermography | 주기적 열 응답 관측 | 열 특성의 공간적 차이 | 모델과 열 확산 |
| Electrical verification | 전기량 및 기능 관측 | 연결 및 요구 불충족 | 물리 형상 자체는 아님 |

X-ray에서 구조가 정상처럼 보인다고 모든 전기 결함이 없다고 단정할 수 없다. 열영상에서 국소 발열이 나타나는 것 또한 발열의 실제 원인을 단독으로 확정하지 못한다.

## 3. 미세구조와 재료 관측

```mermaid
flowchart LR
 A[관측 이상] --> B[광학·비파괴 영상]
 B --> C[위치와 불확실성 검토]
 C --> D[승인된 단면 및 재료 관측]
 D --> E[형태·조성 근거]
 E --> F[전기·공정 이력과 비교]
```

| 기술 | 물리적 개념 | 활용 | 한계 |
|---|---|---|---|
| SEM | 표면 근처 전자 신호 | 형상 및 조성 대비 | 관측 조건에 의존 |
| FIB | 집속 이온빔의 국소 재료 가공 | 단면·분석 시편 준비 | 원래 시료 상태 변경 |
| TEM | 얇은 시편을 투과한 전자 | 내부 미세구조 | 국소 시편·전처리 |
| EDS | 특성 X선 에너지 분석 | 원소 조성 | 공간 분해능과 정량 |
| EBSD | 전자 회절 | 결정 방향 | 시료 표면 상태 |
| XPS | 광전자 에너지 | 표면 화학 상태 | 제한된 관측 깊이 |
| AFM | 탐침과 표면 상호작용 | 표면 형상 및 물성 | 관측 면적 및 모델 |

JEOL 공개 설명 [4,5] 및 ASM EDFAS 자료 [6]는 일반 반도체 산업의 해당 기술을 보여준다. Neuralink가 모든 장비를 보유하거나 실제 특정 결함을 관찰했다는 의미는 아니다.

## 4. 실패 현상과 가설

| 관측 | 가능한 원인 범주 | 독립 검토 |
|---|---|---|
| 연결 단절 | 배선·접합·시료·fixture | 정상 비교와 물리적 근거 |
| 연결 이상 | 배선 및 절연 상태 | 전기 및 구조 관측 |
| 누설 증가 | 재료·소자·환경·계측 | 조건과 시간별 변화 |
| Offset 변화 | 회로·계면·기준 | 독립 계측과 revision |
| 시간 특성 변화 | 전원·온도·소자·배선 | 동일 조건 비교 |
| 간헐적 이상 | 하드웨어·데이터·시험계 | 반복성 및 시간 관계 |
| 장기 기능 저하 | 여러 열화 메커니즘 | 장기 근거 및 경쟁 가설 |

동일 실패 현상은 여러 원인으로 나타날 수 있다. 수율 지도, 사진 또는 파형 하나로 실제 근본 원인을 단정하지 않는다.

## 5. 계측과 통계

확대율은 공간 분해능과 다르다. Pixel/voxel 간격은 장비의 검출 능력과 동일하지 않다. 물리 계측 결과에는 대비, 해상도, 관측 위치와 불확실성이 함께 기록되어야 한다.

| 지표 | 정의 |
|---|---|
| Resolution | 구별 가능한 구조의 공간 범위 |
| Accuracy | 실제 값 또는 위치에 대한 일치도 |
| Repeatability | 동일 조건의 관측 변동 |
| Sensitivity | 실제 결함을 탐지하는 비율 |
| Specificity | 정상 구조를 정상으로 판단하는 비율 |
| Positive predictive value | 탐지한 결함 후보 중 실제 결함 비율 |

가상 제조품 100개에서 실제 결함 20개 중 18개를 찾고, 정상 80개 중 4개를 오판했다면 민감도는 90%, 특이도는 95%, 양성예측도는 81.82%다. 결함의 사전 비율이 달라지면 양성예측도도 변한다. Neuralink 실제 검사 성능이 아니다.

## 6. Evidence chain

```mermaid
flowchart TD
 A[원본 상태 및 관측] --> B[시료와 revision]
 A --> C[계측기 및 환경]
 B --> D[가설별 증거]
 C --> D
 D --> E[반증 및 불확실성]
 E --> F[확인 범위와 미해결 항목]
 F --> G[승인된 변경 및 회귀]
```

| 기록 | 중요한 필드 |
|---|---|
| Problem statement | 현상, 시작 시점, 조건 |
| Sample history | lot, 운송, 조립 및 변경 |
| Reference | 정상 비교와 기준 |
| Measurement | 단위, 교정, 환경 |
| Artifact | 원본 기록과 hash |
| Hypothesis | 복수 원인과 예상 관계 |
| Counterevidence | 가설과 일치하지 않는 관측 |
| Disposition | 확인 범위 및 불확실성 |
| Corrective action | 별도 승인된 변경 |
| Closure | 재현성 및 독립 품질 검토 |

## 7. 리드 검토 매트릭스

| ID | 영역 | 산출물 |
|---|---|---|
| F01 | 현상 정의 | 독립 기록 |
| F02 | 시료 식별 | lot·revision |
| F03 | 정상 비교 | 분포와 기준 |
| F04 | 계측 유효성 | 교정·환경 |
| F05 | 비파괴 영상 | 관측 물리량 |
| F06 | 공간 정합 | 위치·불확실성 |
| F07 | 형상 | 관측 조건 |
| F08 | 재료 | 분해능 및 정량 |
| F09 | 원본 상태 | 변경 전 기록 |
| F10 | 전기 특성 | 요구 및 조건 |
| F11 | 원인 가설 | 복수 가능성 |
| F12 | 반증 | 불일치 증거 |
| F13 | 장기 관측 | 시간별 상태 |
| F14 | 회귀 | 별도 검증 |
| F15 | 독립 심사 | 불확실성 |
| F16 | 결론 | 현상·원인·수정 구분 |

## 8. 참고 자료

1. [Neuralink Analog IC Design and Verification Engineer](https://job-boards.greenhouse.io/neuralink/jobs/6644300003).
2. [Neuralink PRIME Study Progress Update: User Experience](https://neuralink.com/updates/prime-study-progress-update-user-experience/).
3. [Gandhi & Silva, Package Failure Analysis: Flow and Technique, ASM 2019](https://doi.org/10.31399/asm.tb.mfadr7.t91110010) — 공개 초록.
4. [JEOL semiconductor equipment](https://www.jeol.com/products/semiconductor/).
5. [JEOL SEM instrument basics](https://www.jeol.com/products/science/sem.php).
6. [ASM EDFAS Microelectronics Failure Analysis overview](https://www.asminternational.org/edfas/microelectronics-access/).
7. [Schmidt, Non-destructive Techniques for Advanced Board Level Failure Analysis, ASM 2019](https://doi.org/10.31399/asm.tb.mfadr7.t91110025) — 공개 초록.

이번에는 실제 계측 장비·제조품·환자 자료를 사용하지 않았다. 회사의 내부 FA 장비와 검사 결과는 미확인이다.
