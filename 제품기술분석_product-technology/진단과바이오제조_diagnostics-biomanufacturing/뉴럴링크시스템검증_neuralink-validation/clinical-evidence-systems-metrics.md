# BCI 임상 생물통계·검증 증거·시스템 정량 평가: Engineering Evidence Lab III

**2026-12-28 KST | Systems Validation / Clinical Evidence Lead 관점의 독립 리뷰.** [통합 목차](README.md). 기존 [신뢰성 통계](reliability-statistics-engineering-lab.md)가 시간-사건 및 공정능력을 다루었다면, 이 문서는 반복측정·결측·평가변수·검사 오분류와 시스템 지연의 증거 해석을 다룬다. 실제 임상시험 데이터, 환자 기록, 의료기기를 사용하지 않았다. 의학적 판단, 시험 설계 승인이나 규제 제출용 통계 분석계획을 대체하지 않는다.

## 1. Engineering performance와 clinical benefit의 차이

FDA의 2013년 의료기기 핵심 임상 연구 설계 지침 [B1]은 다양한 연구 설계 및 근거 확보 원칙을 다룬다. FDA의 Clinical Outcome Assessment 설명 [B2]은 환자가 느끼고 기능하고 생존하는 측면을 환자, 의료진, 관찰자 또는 표준화 과제로 평가하는 유형을 구분한다.

| 평가 층위 | 일반적 예 | 증거의 의미 |
|---|---|---|
| Electrical performance | 잡음, 데이터 유효성, 지연 | 회로 및 전자 시스템의 특성 |
| Algorithm performance | 예측 오차, 분류 정확도 | 특정 데이터에서의 추정 품질 |
| Task performance | 정해진 화면 과제 성공률 | 지정 조건에서의 기능 |
| Daily activity | 일상 사용, 지원 빈도 | 개인의 사용 경험 |
| Patient-centered outcome | 환자가 중요하게 여기는 기능과 부담 | 승인된 평가 설계 내 임상적 의미 |
| Benefit-risk | 기능적 가치와 위험 | 독립 규제·임상 판단 |

```mermaid
flowchart TD
 A[전기적 관측] --> B[데이터 및 알고리즘 평가]
 B --> C[표준화된 기능 과제]
 C --> D[환자 중심 평가]
 E[별도 안전성 및 신뢰성 근거] --> F[종합적인 benefit-risk 검토]
 D --> F
```

각 단계의 우수한 결과가 다음 단계의 우수성을 자동으로 보장하지 않는다. 전극 수나 평균 지연만으로 환자에게 의미 있는 기능을 설명할 수 없다.

## 2. Endpoint 및 estimand

| 개념 | 질문 |
|---|---|
| Population | 어떤 대상을 연구하는가? |
| Intervention | 평가하는 장치·버전·사용 조건은? |
| Endpoint | 무엇을 어떤 시점과 방법으로 측정하는가? |
| Intercurrent event | 중간에 일어나는 치료 중단·사용 변화 등이 평가에 어떤 의미인가? |
| Summary measure | 집단의 결과를 어떤 통계량으로 표현하는가? |
| Estimand | 연구가 답하려는 정확한 효과 질문은 무엇인가? |
| Estimator | 그 질문을 데이터로 추정하는 방법은 무엇인가? |
| Sensitivity analysis | 중요한 가정이 달라지면 결과가 얼마나 달라지는가? |

Estimand는 단순한 측정 지표 이름과 다르다. 예컨대 실제 사용자 독립성, 연구 중 장치 사용가능성, 유효 세션의 성능 등은 모집단과 중간 사건의 정의에 따라 다른 질문이다. 위는 일반 방법론 설명이며 LINK의 승인된 통계 분석계획이 아니다.

## 3. 반복측정과 pseudoreplication

동일 사용자에게 여러 세션을 기록하면 관측이 풍부해지지만 그 세션 모두를 독립 사용자로 간주하면 안 된다. 다음은 일반 화면 과제의 가상 데이터다. 신경 기록이나 환자 자료가 아니다.

| 가상 평가 단위 | 관측 횟수 | 관측값 |
|---|---:|---|
| A | 100 | 모두 1 |
| B | 1 | 0 |
| C | 1 | 0 |

전체 관측을 같은 가중치로 합치면 100/102≈98.04%다. 먼저 각 단위 평균을 구한 후 세 단위에 같은 가중치를 주면 (1+0+0)/3≈33.33%다. 둘 중 어느 하나가 항상 옳은 것이 아니라 각각 다른 질문을 답한다. 독립된 단위 수는 3이며 102가 아니다.

```mermaid
flowchart LR
 A[3개 독립 가상 평가 단위] --> B[102개 반복 관측]
 B --> C[관측 가중 평균 98.04%]
 A --> D[단위별 평균 후 평균 33.33%]
 C --> E[가중치 및 질문 명시]
 D --> E
```

| 문제 | 검토할 분석 방향 |
|---|---|
| 참가자 내 상관 | 환자/단위 수준으로 군집화 |
| 날짜별 변화 | 시간 및 기저선의 영향 |
| 기관 차이 | 기관과 사용 환경의 층화 |
| 반복 관측의 불균형 | 질문에 적합한 가중치 |
| 작은 독립 표본 | 불확실성 및 참가자별 결과 |
| 여러 평가변수 | 사전에 정한 분석 구조와 탐색적 분석 구분 |

이 문서는 특정 임상 데이터의 모델 선택이나 표본수 결정에 대한 의료·규제 자문이 아니다.

## 4. 결측자료와 분모

가상의 10개 예정 과제 중 8개 관측, 성공 6개, 실패 2개, 결측 2개라고 가정한다.

| 해석 | 결과 |
|---|---:|
| 관측된 결과만 사용 | 6/8 = 75% |
| 결측을 모두 실패로 간주한 극단적 가정 | 6/10 = 60% |
| 결측을 모두 성공으로 간주한 극단적 가정 | 8/10 = 80% |

이 범위는 데이터가 이진 결과이며 예정 과제가 10개로 확정된 단순 예의 가능한 결과 범위이지 신뢰구간이 아니다. 결측이 무작위가 아닐 수 있으므로 관측된 성공률 하나만 전체 성능으로 표현하지 않는다.

| 결측 유형 | 확인할 질문 |
|---|---|
| Not scheduled | 원래 예정되지 않은 관측인가? |
| Missing | 예정되었으나 자료가 없는가? |
| Invalid | 관측은 있지만 평가에 적합하지 않은가? |
| Withdrawal | 추적 중단 사유를 기록했는가? |
| Device unavailable | 기능 가용성 관련 사건과 구분했는가? |
| Protocol deviation | 사전에 정한 평가 조건과 다른가? |

분모 변경, 결측 제외, 기저선 처리, 주요 평가변수 변경을 결과를 본 뒤 임의로 결정하면 선택적 보고 문제가 발생한다. 실제 의료 연구에서는 통계·임상·규제 전문가가 승인한 분석계획을 따른다.

## 5. 시험 지표 p99의 비가산성

실제 end-to-end latency는 각 단계의 동일 사건에 대한 시간을 합치거나 직접 관측해야 한다. 단계별 분위수만 보고 합산하면 틀릴 수 있다.

가상 100개 사건에서 단계 A는 첫 번째 사건만 100 ms, 나머지는 1 ms이고, 단계 B는 두 번째 사건만 100 ms, 나머지는 1 ms다.

| 항목 | nearest-rank p99 |
|---|---:|
| A | 1 ms |
| B | 1 ms |
| A+B, 동일 사건별 합 | 101 ms |

99번째 정렬값 기준으로 A와 B는 각각 1 ms이지만 두 느린 사건의 위치가 달라 전체에서는 98개가 2 ms이고 두 개가 101 ms다. 단계 p99의 합 2 ms는 전체 p99를 나타내지 않는다. 실제 측정에서는 병렬 처리, 시간 정렬, 결측 및 jitter도 별도로 고려한다.

```mermaid
flowchart LR
 A[사건 ID와 A 단계 시간] --> C[동일 사건으로 정합]
 B[사건 ID와 B 단계 시간] --> C
 C --> D[사건별 전체 시간]
 D --> E[전체 지연 분포 및 분위수]
```

## 6. 시스템 검사 품질과 독립 판정

[생산 검사 보고서](manufacturing-test-hil-automation.md)의 가상 100개 부품 데이터를 재현한다.

| 독립 정답 | 검사 거절 | 검사 통과 |
|---|---:|---:|
| 불량 10개 | 9 | 1 |
| 양품 90개 | 3 | 87 |

검사 민감도 90%, 양품을 올바르게 통과시키는 비율 96.67%, 검사 통과 집단의 불량 비율 1/88=1.136%다. 마지막 값은 모집단과 검사 특성에 의존한다. 제조 수율, 임상 위험 또는 실제 Neuralink 불량률을 의미하지 않는다.

## 7. MDDT(Medical Device Development Tools)

FDA MDDT 프로그램 [B3]은 특정 context of use 내에서 평가 결과를 규제 의사결정에 활용할 수 있는 개발 도구의 qualification을 다룬다. FDA는 비임상 평가 모델, 생체표지자 검사, 임상 결과 평가 등 여러 유형을 설명한다. 일반적인 시뮬레이션 코드가 FDA-qualified 도구라는 뜻은 아니다.

| 도구 유형 | 일반 역할 | 검토 질문 |
|---|---|---|
| Non-clinical assessment model | 물리·수학·시험 모델 | 실제 관측에 대한 타당성 |
| Biomarker test | 정의된 생물학적 지표 | 임상 및 측정 근거 |
| Clinical outcome assessment | 환자 관련 기능·경험 | 측정 특성 및 대상 |
| Other | 위 범주에 속하지 않는 평가 도구 | 적합한 context of use |

도구의 승인된 사용 범위와 제품 자체의 승인은 다른 판단이다. 이 문서에 포함된 합성 코드는 MDDT qualification을 받은 도구가 아니다.

## 8. 실제 실행한 23개 공학 자동 검사

[소스 코드](systems_metrics_v3.cjs) · [결과 JSON](systems_metrics_v3_results.json).

JavaScript 실행 환경에서 run() 함수를 실행하여 23개 assertion이 모두 통과했다. 실행한 함수 본문을 포함한 Node.js용 CLI 파일과 실행 결과를 GitHub에 게시했다. 실제 Node CLI 파일 자체를 별도 실행하지는 않았다.

```sh
node systems_metrics_v3.cjs
```

| 검사 그룹 | 수 | 결과 |
|---|---:|---|
| Fitts' law nominal ID | 3 | PASS |
| S-parameter 산술 | 3 | PASS |
| 생산성 및 OEE | 3 | PASS |
| 검사 오분류·분모 | 4 | PASS |
| 반복측정 가중치 | 3 | PASS |
| 결측 극단 범위 | 3 | PASS |
| 분위수 비가산성 | 1 | PASS |
| 작업자·시험대 자원 | 1 | PASS |
| 재검사·무효 결과 보존 | 2 | PASS |
| 합계 | 23 | PASS |

| 추가 수치 | 실제 실행 결과 |
|---|---:|
| 목표 폭 40 px, D=400 px | ID 3.459432 |
| 목표 폭 20 px, D=400 px | ID 4.392317 |
| 가상 반사 계수 크기 0.1 | S11 −20 dB |
| 반사 전력 비율 | 1% |
| Takt time | 2 min/part |
| 이상적 병목 처리량 | 168 parts/day |
| 가상 OEE | 83.79% |
| 소프트웨어 8개 작업, 4개 독립 작업자 | 20분 |
| 물리 시험대 하나, 직렬 8개 작업 | 80분 |

Fitts' law 예제는 MacKenzie의 공개 연구 [B4,B5]에서 설명하는 Shannon 형태의 명목 ID를 사용했다. 실제 측정 throughput 또는 Neuralink BPS가 아니다. 제조·RF·시간 예제도 장치의 실제 사양이 아니다.

## 9. 엔지니어링 리드의 최종 증거 검토

| ID | 검토 항목 | 근거 |
|---|---|---|
| B01 | 질문 및 endpoint | 사전에 정의한 측정과 대상 |
| B02 | 분석 모집단 | 포함·제외 및 변경 이유 |
| B03 | 독립 단위 | 반복과 군집 구조 |
| B04 | 분모 | 예정·관측·유효·실패 |
| B05 | 결측 | 상태 및 이유 |
| B06 | 시간 | 기준과 관측 범위 |
| B07 | 제품 revision | 장치·펌웨어·모델 |
| B08 | 과제 정의 | 난이도 및 지원 |
| B09 | 관측 불확실성 | 시험 환경·장비 |
| B10 | 지연 분포 | 동일 사건별 E2E |
| B11 | 검사 민감도 | 독립 정답 |
| B12 | 평가 도구 | context of use |
| B13 | 통계 가정 | 가중치·모델·민감도 |
| B14 | 원자료 | 승인된 접근 및 lineage |
| B15 | 변경 | 평가 계획과 회귀 |
| B16 | 독립 심사 | 안전·유효성 별도 근거 |

## 10. 참고 출처

- [B1] [FDA Design Considerations for Pivotal Clinical Investigations for Medical Devices, November 2013](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/design-considerations-pivotal-clinical-investigations-medical-devices).
- [B2] [FDA Clinical Outcome Assessments in Medical Device Decision Making](https://www.fda.gov/about-fda/division-patient-centered-development/clinical-outcome-assessments-coas-medical-device-decision-making).
- [B3] [FDA Medical Device Development Tools](https://www.fda.gov/medical-devices/medical-device-development-tools-mddt).
- [B4] [MacKenzie, Fitts' Law as a Research and Design Tool in HCI, 1992](https://www.yorku.ca/mack/hci1992.html).
- [B5] [MacKenzie, Movement Time Prediction in Human-Computer Interfaces, 1992](https://www.yorku.ca/mack/GI92.html).
- [B6] [FDA Applying Human Factors and Usability Engineering to Medical Devices, August 2026](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/applying-human-factors-and-usability-engineering-medical-devices).

공개 페이지의 소개 및 논문 웹 자료를 검토했으며 FDA PDF의 전체 세부 조건을 분석하지 않았다. 실제 LINK의 데이터, 통계 분석계획, 결과 및 의료기기 성능은 미확인이다. 23개 검사 통과는 제한된 독립 산술 예제의 일관성을 보여준다.
