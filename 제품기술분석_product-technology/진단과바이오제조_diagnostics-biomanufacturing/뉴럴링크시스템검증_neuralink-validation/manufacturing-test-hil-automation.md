# Neuralink 생산 검사 시스템: MRU·EATS·HIL·PCBA·Fixture·DFX·생산성

**2026-12-28 | Manufacturing Test Engineering Lead 관점의 독립 공개자료 리뷰.** [통합 목차](README.md). 이전 [박막 공정 및 수율](microfabrication-metrology-yield.md)과 [R1 로봇](robotics-optics-motion.md)을 보완하여 실제 공개 제조 테스트 직무 및 일반 생산 검사 아키텍처를 분석한다. 실제 Neuralink 장치의 접근·구동·플래싱·안전 회로 설정 또는 제조 절차는 다루지 않는다.

## 1. 공식 채용 자료에서 확인한 생산 검사 업무

2026-12-28 확인한 Electrical Test Engineer Intern 공고 [M1]는 수술 로봇 제조팀의 주요 검사 인프라를 설명한다. MRU(Minimal Robot Unit)는 개별 모션 스테이지의 성능을 확인하는 소형 검사 시스템이며, 사내 조립 전 검사와 공급사 출하 전 평가에 활용하는 구상이다. 공개 직무는 PCB 검사기, 케이블 검사, 생산 프로그래밍 스테이션, EATS(Electrical Automated Test Systems), 카메라 교정용 fixture와 작업자 도구 개발도 다룬다.

| 공개 업무 | 일반적인 개발 목적 | 확인되지 않은 부분 |
|---|---|---|
| MRU | 조립 전 스테이지 단위 검사 | 실제 배선·명령·정량 합격 기준 |
| EATS | 전기적 생산 검사 자동화 | 실제 테스트 시퀀스·장비 |
| PCBA tester | 조립 보드의 기능 및 품질 확인 | 회로 및 검사 포인트 |
| Cable tester | 케이블 제조 품질 확인 | 내부 연결 구조 |
| Programming station | 승인된 생산 이미지 관리 | 실제 장치 펌웨어·접근 방식 |
| Optical fixture | 반복 가능한 영상 계측 환경 | 실제 R1 교정 절차 |
| Operator interface | 시험 결과와 상태 전달 | 사내 UI 및 권한 |

Neuralink Manufacturing Engineer 공고 [M2]는 DFX, 생산 시험 및 처리량 병목 제거를 다룬다. Electrical Engineer 공고 [M3]는 이식 장치 및 충전기의 HIL과 생산 QC를 언급하고, Implant Software 공고 [M4]는 생산라인 수락 검사 소프트웨어를 포함한다. 아래는 일반 산업용 시험 설계 예시이지 내부 검사기를 복제한 것이 아니다.

## 2. 시험 계층과 책임 경계

```mermaid
flowchart LR
 A[부품 및 공급사 기록] --> B[입고 검사]
 B --> C[서브어셈블리 검사]
 C --> D[통합 장비 검사]
 D --> E[승인된 출하 판정]
 F[독립 기준물 및 교정] --> B
 F --> C
 F --> D
 G[품질 시스템 및 이력] --> E
```

| 검사 계층 | 목적 | 불충분한 해석 |
|---|---|---|
| Incoming quality | 입고 부품·문서 상태 | 공급사가 검사했으므로 무결함 |
| ICT | 일부 보드 연결 및 부품 검사 | 제품 기능 검증과 동일 |
| Flying probe | 프로브 기반 전기 검사 | 모든 결함의 탐지 |
| Functional test | 명세에 정의된 기능 확인 | 장기 신뢰성 입증 |
| End-of-line | 제품 또는 조립 상태의 수락 | 설계 검증 전체 대체 |
| Design verification | 요구사항 충족 근거 | 임상 유효성 확정 |
| Reliability qualification | 시간·환경에 따른 특성 | 모든 사용자의 실제 수명 |
| Clinical evaluation | 환자 중심 안전·기능 | 별도 제조 검사 생략 |

ICT, flying probe 등은 일반 생산 기술의 비교이며 Neuralink의 실제 장비 사용을 단정하지 않는다.

## 3. 검사 시스템 자체의 검증

검사기가 장치보다 먼저 잘못될 수 있다. 불량을 통과시키는 false acceptance와 양품을 거절하는 false rejection은 비용 및 품질에 영향을 준다. 알려진 정답을 가진 표준물체나 독립 판정 자료를 이용해 검사 방법의 정확성을 평가한다.

| 개념 | 의미 |
|---|---|
| DUT | Device Under Test, 평가 대상 |
| Fixture | 반복 가능한 기구·전기적 관측 환경 |
| Golden reference | 정의된 기준과 비교 근거 |
| Calibration | 계측기 응답과 기준의 관계 확인 |
| MSA | 반복성·재현성·편향 등 측정 변동 평가 |
| Guard band | 측정 불확실성을 반영한 판정 경계의 개념 |
| Test coverage | 요구사항 및 결함 유형에 대한 검사 범위 |
| Traceability | DUT·fixture·software·기준물·결과의 연결 |

가상 교육용 부품 100개에 독립 판정상 불량 10개, 그중 검사기가 9개를 불량으로 분류하고 양품 90개 중 3개를 잘못 거절했다고 가정한다.

| 구분 | 개수 |
|---|---:|
| 실제 불량이며 검사 거절 | 9 |
| 실제 불량이나 검사 통과 | 1 |
| 실제 양품이나 검사 거절 | 3 |
| 실제 양품이며 검사 통과 | 87 |

검출 민감도 9/10=90%, 양품 통과율 87/90≈96.67%다. 검사 통과 제품 88개 중 불량 1개이므로 관측된 출하 집단 내 불량 비율은 1/88≈1.14%다. 이는 가상 숫자이며 회사의 불량률이 아니다. 모집단의 불량 비율에 따라 검사 후 위험이 달라진다.

## 4. HIL 및 simulation의 역할

```mermaid
flowchart TD
 A[요구사항 및 인터페이스 계약] --> B[소프트웨어 모의 모델]
 B --> C[SIL]
 B --> D[일반 전자 실험용 HIL]
 E[독립 기준 계측] --> D
 C --> F[모델 및 실제 관측 비교]
 D --> F
 F --> G[불일치 추적 및 회귀]
 G --> H[별도 품질 검토]
```

| 평가 방법 | 확인되는 범위 | 한계 |
|---|---|---|
| Model-in-the-loop | 알고리즘·수학적 모델 | 실물·컴파일 결과 미포함 |
| Software-in-the-loop | 컴파일 또는 실행 코드의 모델 동작 | 실제 전기 인터페이스·시간 제약 제한 |
| Hardware-in-the-loop | 일부 실제 하드웨어와 모의 환경의 상호작용 | 모델·fixture·환경의 타당성 필요 |
| Bench characterization | 실제 전기·기구 특성 | 실제 사용자 전체 환경과 다름 |
| Production acceptance | 정의된 출하 검사 | 모든 설계 요구 및 임상 결과 대체 불가 |

실제 HIL은 제어 장치와 환경 모델 사이의 시간 일관성, 신호의 범위, 모델의 불확실성 및 독립 안전 심사를 포함한다. 본문은 의료기기나 로봇의 실제 구동 또는 안전 메커니즘 변경 방법을 제공하지 않는다.

## 5. 시험 결과의 상태 정의

```mermaid
stateDiagram-v2
 [*] --> Planned
 Planned --> Running
 Running --> Pass: evidence complete
 Running --> Fail: requirement violated
 Running --> Invalid: test conditions not valid
 Running --> Aborted: execution interrupted
 Pass --> Reviewed
 Fail --> Reviewed
 Invalid --> Reviewed
 Aborted --> Reviewed
 Reviewed --> [*]
```

이 상태도는 일반 품질 기록의 개념이며 실제 Neuralink 로봇이나 의료기기 상태 머신이 아니다.

| 결과 | 뜻 | 품질 보고 |
|---|---|---|
| PASS | 정의한 요구 및 시험 조건에 대해 적합 | 원시 증거와 기준 유지 |
| FAIL | 요구 위반 관측 | 실패 원인 및 이력 |
| INVALID | 시험 자체가 유효하지 않음 | 결과를 PASS로 처리하지 않음 |
| ABORTED | 실행이 중단됨 | 중단 원인과 부분 기록 |
| NOT RUN | 예정되었지만 실행되지 않음 | 전체 분모에 표시 |
| RETEST | 별도의 재검사 | 최초 결과를 삭제하지 않음 |

재검사 후 PASS는 최초 검사에서 오류가 없었다는 뜻이 아니다. 반복 시 합격한 결과만 취하면 검사 품질과 불량률을 왜곡한다.

## 6. 생산성: cycle time, takt time, throughput

Takt time은 가용 생산시간/요구 수량이다. Cycle time은 특정 작업 또는 단계의 수행 시간이다. 예를 들어 일반 센서 제품의 하루 순가용시간 420분, 수요 210개라면 takt time은 2분/개다.

3개 독립 공정의 cycle time이 각각 1.2, 2.5, 1.6분이고 모든 공정이 동시에 지속 운영된다는 이상적 모델에서 병목은 2.5분 단계, 최대 168개/420분이다. 라인 시작·종료 손실, downtime, 수율, 교체시간, 작업자 및 대기 조건은 제외했다.

| 지표 | 정의 | 주의 |
|---|---|---|
| Takt | 가용시간/고객 수요 | 생산 능력 자체가 아님 |
| Cycle time | 작업별 수행시간 | setup 및 대기 포함 여부 |
| Bottleneck | 처리량 제한 단계 | 제품군에 따라 변화 |
| FPY | 첫 시도 합격 비율 | 재검사 합격과 분리 |
| OEE | availability × performance × quality | 각 구성 정의가 필요 |
| WIP | 공정 내 작업량 | 생산 속도와 재고 비용 |
| Test time | 실제 검사 시간 | fixture setup 및 보고 시간 별도 |
| Retest rate | 재검사 빈도 | 측정 및 설계 품질 원인 구분 |

OEE의 가상 값 0.90×0.95×0.98=83.79%는 세 비율의 산술이다. 제조 수율과 같은 지표가 아니다. 생산 시간을 줄이기 위해 승인된 검사 커버리지나 안전 검토를 생략하면 안 된다.

## 7. DFX 관점의 설계 피드백

| 개념 | 주된 질문 |
|---|---|
| DFM | 공정을 안정적으로 반복할 수 있는가? |
| DFA | 조립 절차의 오류와 변동을 줄일 수 있는가? |
| DFT | 승인된 검사에서 요구 특성을 관측할 수 있는가? |
| DFR | 예상 사용기간 동안 고장 기전을 관리하는가? |
| DFS | 유지관리·지원이 가능한가? |
| Poka-yoke | 잘못된 조립 및 사용을 설계 차원에서 줄이는가? |

DFX 최적화에서 좋은 생산성이 임상 기기 안전성보다 우선할 수 없다. 의료기기의 변경은 품질·규제 조직의 독립 검토를 통해 판단한다.

## 8. 검증 증거 매트릭스

| ID | 검토 영역 | 산출물 |
|---|---|---|
| M01 | DUT identification | lot·revision·serial |
| M02 | Test requirement | 기준 및 버전 |
| M03 | Fixture version | 설계 및 교정 |
| M04 | 계측기 | 불확실성 및 교정 |
| M05 | 검사의 민감도 | 독립 분류 근거 |
| M06 | 잘못된 거절 | 양품 기준 및 분포 |
| M07 | 누락 및 중단 | 전체 실행 이력 |
| M08 | Retest | 초기 및 후속 결과 |
| M09 | HIL 모델 | 적용 범위·시간 경계 |
| M10 | 설비 버전 | 하드웨어·SW 추적 |
| M11 | 작업자 UI | 사용성 및 오류 방지 |
| M12 | 공급사 이력 | 품질·변경 기록 |
| M13 | 처리량 | cycle time·병목 |
| M14 | 수율 | 조건부 분모·재작업 |
| M15 | 비적합 | CAPA 및 승인 |
| M16 | 출하 | 품질 결정과 증거 연결 |

## 9. 출처 및 제한

- [M1] [Neuralink Electrical Test Engineer Intern](https://job-boards.greenhouse.io/neuralink/jobs/8197808003).
- [M2] [Neuralink Manufacturing Engineer](https://job-boards.greenhouse.io/neuralink/jobs/7668502003).
- [M3] [Neuralink Electrical Engineer, Implant Embedded Systems](https://job-boards.greenhouse.io/neuralink/jobs/7702524003).
- [M4] [Neuralink Software Engineer, Implant](https://job-boards.greenhouse.io/neuralink/jobs/6569010003).
- [M5] [FDA Quality Management System Regulation](https://www.fda.gov/medical-devices/postmarket-requirements-devices/quality-management-system-regulation-qmsr).

공개 직무의 내용과 일반 생산 방법론을 연결했다. 실제 MRU/EATS의 구현, 시험 대상의 합격 수치, 제조량·수율·공급사, 임상 기기 출하 기준 및 내부 절차는 미확인이다.
