# Silicon DFT·ATPG·MemoryBIST·ATE·수율 학습: 제조 실리콘 검사의 공학

**2026-12-28 | Silicon Test / Product Engineering Lead 관점의 독립 분석.** [통합 목차](README.md). Neuralink의 실제 공개 Silicon Project Lead 공고 [1]는 wafer와 packaged-part ATE, 실리콘 qualification, 공급망 및 생산 전환을 포함한다. Physical Design 공고 [2]는 DFT insertion과 RTL-to-gate 검증을 명시한다. 이는 회사의 업무 범위이며 실제 scan architecture, test access, 생산 패턴, 불량률은 공개 확인되지 않았다.

## 1. 기능 검증과 제조 검사

| 구분 | 대상 | 증거 |
|---|---|---|
| RTL verification | 설계 명세·논리 | simulation, formal, assertion |
| DFT | 제조 결함의 관측 가능성 | 구조적 검사 설계와 검증 |
| ATE | 제조된 개별 칩 | 검사 결과·조건·bin |
| Characterization | 실제 칩의 특성 분포 | PVT 및 실측 |
| Qualification | 신뢰성 평가 | 승인된 장기 및 환경 증거 |
| Production ramp | 공정 및 수율의 안정성 | lot·wafer·공급사 추적 |

기능 simulation에서 통과한 RTL을 사용하더라도 제조 과정에서 결함이 발생할 수 있다. 반대로 구조적 검사에 합격한 칩도 설계 오류, 모델과 실리콘의 차이 또는 장기 열화를 보일 수 있다. 서로 다른 증거를 결합해야 한다.

```mermaid
flowchart LR
 A[설계 및 RTL 검증] --> B[DFT 및 test model]
 B --> C[제조]
 C --> D[Wafer sort]
 D --> E[Package assembly]
 E --> F[Final test]
 F --> G[Qualification과 품질 검토]
 D -. 결함 통계 .-> H[수율 학습]
 F -. 결함 통계 .-> H
 H -. 공정 및 설계 개선 .-> A
```

## 2. DFT와 ATPG의 개념

DFT(Design for Testability)는 내부 논리 상태의 controllability와 observability를 개선하는 설계 개념이다. ATPG(Automatic Test Pattern Generation)는 정의한 fault model을 검출할 입력 및 기대 결과를 생성한다. 실제 Neuralink의 디버그 연결, scan 접근 방법, test pattern은 다루지 않는다.

| 기술 | 일반 역할 | 한계 |
|---|---|---|
| Scan | 저장 소자의 상태에 관한 제조 검사 관측 | 모든 물리 결함을 설명하지 않음 |
| ATPG | fault model에 대응하는 시험 패턴 | 모델의 완전성 및 관측 조건 |
| Test compression | 시험 데이터 및 시간 축소 | 압축·패턴·전력 검증 필요 |
| LogicBIST | 내장된 논리 검사 구조 | 진단 및 커버리지 한계 |
| MemoryBIST | 내장 메모리 검사 | 모든 동적 결함이나 retention 보장 아님 |
| BISR | 여분 구조에 기반한 메모리 수리 개념 | 승인된 품질·설계 요구 필요 |
| Mixed-signal test | 아날로그 및 혼합신호 회로 평가 | 디지털 stuck-at 모델만으로 불충분 |
| Multi-die DFT | 적층 또는 다중 다이의 검사성 | 조립 전후 접근 및 품질 근거 |

Siemens Tessent의 공개 자료 [3–5]는 일반 산업에서 이러한 기술을 구현하는 제품을 소개한다. Neuralink가 해당 도구를 사용하거나 특정 구성으로 테스트한다는 의미는 아니다.

## 3. Fault model과 실제 물리 결함의 차이

| 모델 | 추상화 | 다른 독립 증거 |
|---|---|---|
| Stuck-at | 논리 신호가 0 또는 1로 고정 | 실제 결함 위치 및 원인 |
| Transition | 신호 변화의 시간적 문제 | 실제 동작 조건 및 타이밍 |
| Bridging | 연결 사이 결합 또는 단락의 모델 | 회로·물리 분석 |
| Cell-aware | 셀 내부 물리 결함을 반영하는 모델 | 공정·라이브러리의 정확성 |
| Memory fault | 메모리 셀 또는 동작의 오류 모델 | 실제 메모리 구조 및 조건 |
| Parametric defect | 정상 논리값에서도 특성 이탈 | 전기 특성화 및 계측 |
| Intermittent failure | 특정 조건에 간헐적으로 발생 | 장시간 기록 및 재현성 |

Stuck-at fault coverage 99%가 모든 물리 결함 99%를 검출했다는 뜻은 아니다. 대상 fault 목록, untestable/aborted 분류, 패턴 및 회로 모델의 버전을 명시해야 한다.

### 범용 교육용 논리 회로

가상의 AND 게이트 Y=A∧B에서 정상 truth table은 00→0, 01→0, 10→0, 11→1이다. 출력 고정 0 또는 고정 1이라는 두 추상 모델에 대해 정상 결과와 달라지는 입력을 계산할 수 있다. 이것은 실제 칩의 test access나 제조 패턴이 아니다. 이 프로젝트의 오프라인 코드는 이러한 소형 조합논리 모델만 검사한다.

## 4. 검출률과 커버리지 분모

가상 fault 100개 중 90개 검출, 5개 untestable, 5개 미검출인 경우:

- 전체 모델 대비 검출 비율: 90/100=90%.
- untestable을 제외한다는 정의하의 test coverage: 90/95≈94.74%.
- 두 정의를 모두 명시해야 한다.
- untestable을 제외하는 근거를 검토해야 한다.

| 지표 | 정의 예시 | 유의점 |
|---|---|---|
| Fault coverage | 검출 fault / 전체 모델 fault | 도구 정의 및 분모 |
| Test coverage | 검출 fault / 검출 가능한 것으로 분류된 fault | 분류 기준 |
| Pattern count | 패턴 수 | 패턴 길이·실행 시간과 다름 |
| Test time | 실제 검사에 소요되는 시간 | 접촉·setup·재검사 포함 여부 |
| Yield | 전체 검사 대상 중 합격 비율 | 첫 검사와 최종 합격 구분 |
| Escape | 실제 불량인데 통과한 결과 | 독립 정답 및 사후 추적 필요 |

## 5. MemoryBIST와 메모리 신뢰성

내장 메모리는 논리 회로와 구조 및 오류 유형이 다르다. SRAM의 저장값, 주소 선택, 읽기·쓰기, 인접 셀 간 관계, 동작 상태 등이 모델에 포함될 수 있다. MemoryBIST는 테스트 논리를 메모리 근처에 두는 개념이다. 실제 의료용 칩에서 BIST를 실행하거나 상태를 변경하는 방법은 설명하지 않는다.

| 범주 | 일반적인 관측 |
|---|---|
| Data integrity | 기대 저장값과 관측값 비교 |
| Address behavior | 논리 주소와 기대 데이터의 대응 |
| Coupling | 서로 다른 데이터 요소의 상호 영향 |
| Retention | 시간 경과와 상태 유지의 관계 |
| Timing | 정의된 속도에서 읽기·쓰기 특성 |
| ECC | 오류 검출·정정의 범위 |
| Repair | 승인된 여분 자원과 품질 판정 |

ECC가 모든 메모리 오류를 복구하는 것은 아니다. 코드의 정정 범위, 다중 오류와 검출 실패, 실제 동작 조건은 별도 검증이 필요하다.

## 6. ATE 데이터 흐름과 검사 비용

```mermaid
flowchart LR
 A[Test specification 및 revision] --> B[검사 프로그램]
 B --> C[독립 교정 장비]
 C --> D[가상 wafer 또는 package lot]
 D --> E[측정값과 bin]
 E --> F[Wafer map 및 수율 분석]
 F --> G[공정·설계·품질 검토]
```

가상 범용 제조 사례: 4개 병렬 검사 사이트, 제품당 이상적 2초, 한 배치가 네 칩을 검사한다면 검사 시간만 고려한 최대 이론 처리량은 2개/초다. 사이트 효율, 병렬 자원 공유, setup, 접촉 실패 및 재검사, 장비 정지로 실제 처리량은 감소한다. Neuralink의 생산량 또는 시험 시간과 무관하다.

| 검사 단계 | 정보 예 |
|---|---|
| Wafer probe | die 좌표, 전기 검사, lot |
| Package final test | 조립 후 기능·전기 특성 |
| Parametric bin | 기준과 특성 범위 |
| Functional bin | 정의한 기능 검사 결과 |
| Failure analysis | 독립적인 원인 검토 |
| Retest | 별도 실행, 최초 이력 보존 |
| Outgoing quality | 승인된 출하 근거 |

## 7. 수율 학습과 원인 분석

Wafer map에서 특정 공간에 불량이 집중될 경우 공정·장비·기판·측정 fixture의 영향 등 복수 가설을 검토해야 한다. 지도만으로 물리 원인을 확정할 수 없다.

```mermaid
flowchart TD
 A[제조 검사에서 관측한 이상] --> B[검사기 및 접촉 상태]
 A --> C[Wafer/lot 공간 패턴]
 A --> D[설계 및 공정 revision]
 A --> E[전기 및 시간적 특성]
 B --> F[가설별 독립 근거]
 C --> F
 D --> F
 E --> F
 F --> G[승인된 원인 분석 및 변경 검증]
```

| 자료 | 분석 목적 |
|---|---|
| Wafer ID, die coordinate | 위치 및 lot 추적 |
| Test program revision | 검사 조건 변경 분리 |
| Fixture and tester | 측정 영향 및 재현성 |
| Fail bin | 오류의 관측 범주 |
| Parametric measurement | 분포와 이동 |
| Package trace | 조립 이후 문제 |
| Qualification result | 장기 특성의 별도 증거 |

## 8. 검증 매트릭스

| ID | 항목 | 산출물 |
|---|---|---|
| T01 | DFT 명세 | 요구·revision |
| T02 | Fault model | 분류와 대상 |
| T03 | Fault coverage | 전체 분모 |
| T04 | Test coverage | 제외 근거 |
| T05 | Pattern verification | 독립 검증 |
| T06 | Memory test | 적용 모델 |
| T07 | Mixed-signal | 별도 전기 특성 |
| T08 | DFT timing/power | 동작 조건 |
| T09 | ATE correlation | 실측 및 모델 |
| T10 | Tester calibration | 불확실성 |
| T11 | Lot and wafer trace | 품질 추적 |
| T12 | Retest | 초기 및 후속 기록 |
| T13 | Diagnosis | 원인 가설과 반증 |
| T14 | Qualification | 장기 근거 |
| T15 | Change review | 영향을 받는 시험 |
| T16 | Release evidence | 승인된 품질 결정 |

## 9. 출처

1. [Neuralink Technical Project Lead, Silicon Engineering](https://job-boards.greenhouse.io/neuralink/jobs/8215682003).
2. [Neuralink Physical Design and Verification Engineer](https://job-boards.greenhouse.io/neuralink/jobs/8197036003).
3. [Siemens Tessent test solutions](https://www.siemens.com/en-us/products/ic/tessent/test/).
4. [Siemens MemoryBIST](https://www.siemens.com/en-gb/products/ic/tessent/test/memorybist/).
5. [Siemens ATPG overview, 2026-04-20](https://blogs.sw.siemens.com/xcelerator-academy/2026/04/20/unlocking-efficiency-a-deep-dive-into-tessent-atpg-for-digital-ic-testing/).

실제 Neuralink 시험 구조, 벡터, 제조 수율 및 ATE 장비 공급사에는 접근하지 않았다. 이 글은 공개 직무와 독립적인 산업 기술의 분석이며 생산 검사나 의료기기 안전을 검증한 결과가 아니다.
