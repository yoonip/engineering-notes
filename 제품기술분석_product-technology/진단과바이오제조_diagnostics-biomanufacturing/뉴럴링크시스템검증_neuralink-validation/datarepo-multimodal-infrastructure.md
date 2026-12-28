# Neuralink datarepo·데이터 엔지니어링·신경 연구 재현성: 멀티모달 데이터 플랫폼 기술 분석

**2026-12-28 | Data / Systems Engineering Lead 설계 리뷰.** [전체 목차](README.md). 공개 datarepo의 설계와 범용 데이터 관리 원칙을 분석한다. Neuralink 내부 서비스, 환자 기록, 모델 학습 데이터는 접근하거나 수집하지 않았다.

## 1. 왜 BCI 개발은 데이터 플랫폼 문제인가?

한 개의 신경 인터페이스를 개선하려면 반도체 시험, 제조 검사, 시간별 장치 기록, 영상, 연구 데이터, 소프트웨어 버전 및 결과를 연결해야 한다. 데이터가 많다는 것보다 각각의 근거가 어떤 장치·시간·버전에 해당하는지 추적 가능한 것이 중요하다.

Neuralink는 2025-06-22 datarepo의 첫 공개 구성요소인 catalog를 발표했다 [D1]. 공개 GitHub 문서 [D2]는 Python 선언형 카탈로그, Parquet/Delta Lake 연결, 사용자 정의 테이블, 정적 웹 카탈로그, ROAPI 설정 생성 기능을 설명한다. 이는 데이터를 관리하는 도구의 공개이며 Neuralink의 실제 환자 데이터 공개가 아니다.

```mermaid
flowchart LR
 A[반도체·공정 기록] --> F[선언형 카탈로그]
 B[비임상 센서 기록] --> F
 C[승인된 연구 자료] --> F
 D[영상 및 관측 자료] --> F
 E[소프트웨어 평가] --> F
 F --> G[통합 질의 인터페이스]
 F --> H[정적 카탈로그]
 F --> I[ROAPI 설정]
 G --> J[재현 가능한 분석]
 H --> J
 I --> J
```

위 그림은 공개 기능을 개념적으로 묶은 것으로 내부 배포망의 구성도가 아니다.

## 2. 데이터 형식과 시스템 계층

| 기술 | 역할 | 혼동하기 쉬운 점 |
|---|---|---|
| Object storage | 대형 객체 및 파일 저장 | 데이터베이스 쿼리 엔진과 다름 |
| Relational DB | 관계·트랜잭션을 관리 | 모든 대형 영상 파일을 직접 저장해야 하는 것은 아님 |
| Parquet | 컬럼 지향 저장 파일 형식 | 그 자체로 다중 파일 트랜잭션 관리가 되는 것은 아님 |
| Delta Lake | 데이터 파일과 트랜잭션 로그를 이용한 테이블 관리 | Parquet 단일 파일과 다른 계층 |
| Arrow | 컬럼형 데이터의 메모리 표현 및 교환 | 파일 형식·분산 저장과 구분 |
| Polars | 데이터프레임 분석 엔진 | 자체가 환자 데이터베이스는 아님 |
| DataFusion | Arrow 기반 질의 엔진 | 저장소·권한 관리 전체를 대체하지 않음 |
| ROAPI | 데이터에 대한 질의 API 제공 | 카탈로그를 생성했다고 접근 통제가 자동으로 완성되는 것은 아님 |
| datarepo | 여러 데이터원 정의와 통합 질의 인터페이스 | 모든 내부 ingestion 및 LLM 시스템이 공개된 것은 아님 |

공개 datarepo 설명 [D2]은 특정 엔진의 사용과 선언적 인터페이스를 제시한다. 실제 Neuralink 내부 클러스터 규모·처리량·비용·서비스 계정 정책은 확인하지 못했다.

## 3. 데이터 모델을 분리하는 법

신뢰할 수 있는 분석의 기본은 측정 원시값, 품질 상태, 기록 시점, 분석 버전과 평가 결과를 분리하고 고유한 식별자로 연결하는 것이다. 아래는 일반 산업용 가상 시험에 대한 예시이며 실제 Neuralink DB schema가 아니다.

| 테이블 | 고유 키 | 주요 필드 | 관계 |
|---|---|---|---|
| device_lot | lot_id | 공정 revision, 공급사 코드 | device와 연결 |
| device | device_id | lot_id, revision, 제조일 | run과 연결 |
| run | run_id | device_id, 시작·종료, 조건, test_id | 측정과 연결 |
| measurements | run_id + sample_id | 값, 단위, clock domain, 품질 | run과 연결 |
| artifacts | artifact_id | run_id, file hash, format | 원시 자료 참조 |
| software_version | version_id | 코드 commit, 설정 hash | 분석과 연결 |
| analysis | analysis_id | input artifact, version_id, 결과 | 검증 근거 |
| disposition | review_id | 범위, 검토 상태, 증거 참조 | 품질 검토 |

```mermaid
erDiagram
 DEVICE_LOT ||--o{ DEVICE : contains
 DEVICE ||--o{ RUN : executes
 RUN ||--o{ MEASUREMENT : produces
 RUN ||--o{ ARTIFACT : produces
 ARTIFACT ||--o{ ANALYSIS : input
 SOFTWARE_VERSION ||--o{ ANALYSIS : computes
 ANALYSIS ||--o{ DISPOSITION : reviews
```

실제 참가자·의료 자료를 연결할 때에는 동의, 목적 제한, 승인된 접근 및 비식별화의 한계를 별도로 검토해야 한다. 식별자를 다른 번호로 바꾸는 것만으로 익명성이 보장되지는 않는다.

## 4. 시간 동기와 데이터 정합

| 시간 유형 | 예시 | 분석 위험 |
|---|---|---|
| Event time | 센서에서 사건이 발생한 시점 | 클럭 도메인 간 오차 |
| Receive time | 수신기가 데이터를 받은 시점 | 버퍼 및 전송 지연 |
| Processing time | 분석기가 처리한 시점 | 스케줄링 및 재처리 |
| Wall clock | 달력 시간 | 시간 보정과 시간대 |
| Monotonic clock | 한 장치 내 경과 시간 | 다른 장치와 직접 비교 불가 |
| Version time | 소프트웨어 또는 설정 유효 기간 | 과거 데이터에 최신 버전을 잘못 적용 |

시간값을 하나의 열로 합치면 장시간 지연과 수신 순서 오류를 구분하기 어렵다. 데이터 조인에서 가장 가까운 타임스탬프가 동일한 사건이라는 가정 역시 잘못될 수 있다. 시간 정합의 근거와 불확실성을 기록해야 한다.

## 5. 결측과 분모 문제

다음 일반 SQL은 가상의 장비 시험 스키마를 설명하는 예제이며 실행하거나 실제 datarepo API에 연결한 것은 아니다.

```sql
SELECT
    r.lot_id,
    COUNT(*) AS scheduled_runs,
    COUNT(m.run_id) AS observed_runs,
    SUM(CASE WHEN m.valid = 1 THEN 1 ELSE 0 END) AS valid_runs,
    AVG(CASE WHEN m.valid = 1 THEN m.metric ELSE NULL END) AS valid_mean
FROM scheduled_runs AS r
LEFT JOIN single_summary_per_run AS m ON r.run_id = m.run_id
GROUP BY r.lot_id;
```

이 SQL의 전제는 single_summary_per_run이 run_id당 최대 한 행이라는 것이다. 일대다 관계를 검증하지 않으면 조인으로 분모가 늘어날 수 있다. INNER JOIN만 사용하면 결과가 없는 시험이 분석에서 사라진다. 0과 NULL, invalid, missing, not scheduled를 별도로 취급한다.

```mermaid
flowchart LR
 A[계획한 시험 목록] --> C[키 및 cardinality 검증]
 B[관측한 요약 기록] --> C
 C --> D[LEFT JOIN]
 D --> E[유효]
 D --> F[무효]
 D --> G[누락]
 E --> H[값의 통계]
 F --> I[전체 분모 및 품질 보고]
 G --> I
 E --> I
```

### 재현성을 위한 최소 정보

- 동일 코드 commit과 설정 hash.
- 원본 파일의 content hash와 변경 불가 버전.
- 데이터 추출 질의와 필터 및 실행 시점.
- 지표 정의, 결측 처리, 분모 및 단위.
- 종속 라이브러리와 실행 환경의 버전.
- 생성된 산출물과 검토 기록.

해시 일치는 같은 바이트임을 보여주지만 그 파일이 사실이거나 완전하다는 것을 입증하지 않는다. 원본 생성 경로, 승인 및 측정 품질은 별도 근거다.

## 6. Neurodata Without Borders (NWB)와 DANDI

공개 데이터 연구를 위한 다른 생태계로 NWB와 DANDI가 있다 [D3,D4]. NWB는 여러 종류의 신경생리 기록을 공통 데이터 표준과 소프트웨어로 표현한다. DANDI는 NIH BRAIN Initiative의 연구 자료 보관·공유 플랫폼이다.

| 구분 | datarepo | NWB | DANDI |
|---|---|---|---|
| 주된 역할 | 다중 데이터원 카탈로그 및 질의 | 신경생리 데이터 표현 표준 | 연구 데이터 보관·발견·공유 |
| 데이터 생성 | 사용자의 데이터 연결 | 표준으로 표현 | 승인 및 정책에 따라 보관 |
| 공개 여부 | 도구의 공개 | 표준과 도구의 공개 | 개별 데이터의 조건에 따라 접근 |
| 연구 가치 | 조직 내 근거의 연결 | 연구 데이터의 상호운용 | 재현 연구용 자료 탐색 |

이 세 가지는 대체재로만 볼 필요가 없다. 데이터의 표현 표준, 보관 위치, 질의 카탈로그는 서로 다른 계층이다. 이 문서는 특정 실제 신경 데이터셋을 다운로드하거나 분석하지 않았다.

## 7. 50,000시간 신경 데이터 발표를 시스템 관점에서 평가

2026-10-01 공식 발표 목록 [D5]은 50,000시간 비라벨 데이터 사전학습과 장기간 교정 없이 동작하는 디코더를 소개한다. 여러 사용자의 자료를 하나로 학습할 때 데이터 출처·장치·세션·기간의 편중과 동의 범위를 다뤄야 한다. 50,000시간이 50,000개의 독립 참가자 또는 독립 표본을 뜻하지 않는다.

| 계층 | 기술 문제 | 평가 방법의 방향 |
|---|---|---|
| Ingestion | 원시 기록 완전성 | 기록 유효 범위 및 누락 |
| Storage | 대용량 파일·메타데이터 | 버전 및 데이터 연결 |
| Feature | 입력 표현 변화 | 모델과 특징 버전 |
| Split | 학습·평가 누출 | 시간·참가자·세션 단위 분할 |
| Training | 편향 및 학습 비용 | 대상 분포 및 불확실성 |
| Evaluation | 미래 세션 일반화 | 독립 데이터와 사용자별 성능 |
| Release | 변경 이력 | 재평가 및 승인 범위 |

실제 내부 사전학습 모델, 장치별 데이터 저장 규모, 참가자 비율, 데이터 분할 및 계산 비용은 공개 확인하지 못했다.

## 8. 실제 실행한 추가 정량 실습

- [technology_metrics.cjs](technology_metrics.cjs)
- [technology_metrics_results.json](technology_metrics_results.json)

실행 방법: Node.js 환경에서 `node technology_metrics.cjs`. 함수 본문을 JavaScript 실행 환경에서 직접 실행해 9개 assertion을 확인하고, 동일 함수와 결과 JSON을 게시했다. 별도의 Node CLI 실행은 하지 않았다.

| 실험 | 실제 계산 결과 | 엔지니어링 의미 |
|---|---:|---|
| 일치하는 인공 텍스트 | WER 0% | 편집거리 기준 확인 |
| 부정어 삭제 | WER 25% | 단어 오차와 의미 오차가 다름 |
| 삽입이 많은 인공 텍스트 | WER 200% | WER는 100% 초과 가능 |
| 참조 단어 없음 | null | 잘못된 분모 방지 |
| 가상 PCA의 첫 축 설명분산 | 99.0099% | 높은 분산 설명이 정답 정보 보존을 보장하지 않음 |
| 가상 정답의 상수 예측 | RMSE 1 | 첫 축에서 정답 정보가 없을 수 있음 |
| 가상 정답 축 사용 | RMSE 0 | 예시에서 정답을 직접 정의한 축, 일반화 성능 아님 |
| 640×480 8-bit 30 FPS 일반 영상 | 73.728 Mb/s | 비압축 데이터율 |
| 32×32 8-bit 30 FPS 일반 화면 | 245.76 kb/s | 가상 화면, 시각 보철 사양 아님 |
| 가상 시험 조인 | 4개 중 유효 3, 무효 1 | 전체 분모 보존 |
| 가상 시험 유효 평균 | 1.0 | 무효를 0으로 대체하지 않음 |

이 테스트는 작은 결정론적 산술 예제다. 실제 datarepo 패키지, SQL 서버, Neuralink BCI, 환자 데이터, 음성 AI 모델 또는 임상 결과를 테스트하지 않았다.

## 9. 리드 관점의 데이터 품질 검토 매트릭스

| ID | 확인 항목 | 필요 증거 |
|---|---|---|
| D01 | 자료 출처 | 승인된 목적과 source ID |
| D02 | 스키마 | 데이터 사전 및 단위 |
| D03 | 조인 cardinality | 키 유일성 및 분모 |
| D04 | 시간 정합 | clock domain, 변환 오차 |
| D05 | 결측과 무효 구분 | 품질 상태 및 이유 |
| D06 | 원시 데이터 무결성 | 파일 hash와 생성 근거 |
| D07 | 데이터 버전 | immutable snapshot 또는 commit |
| D08 | 질의 재현 | SQL·필터 및 실행 환경 |
| D09 | 데이터 접근 | 승인 및 목적 제한 |
| D10 | 연구 데이터 분할 | 참가자·세션·날짜 |
| D11 | 지표 정의 | metric version과 조건 |
| D12 | 분석 재실행 | 입력·코드·결과의 추적 |
| D13 | 변경 평가 | 비교 가능성과 영향 |
| D14 | 배포 자료 | 승인된 공개 범위 |
| D15 | 공개 라이브러리 | 버전·라이선스·문서 |
| D16 | 독립 검토 | 누락된 증거와 한계 |

## 10. 공개 출처

- [D1] [Neuralink datarepo announcement, 2025-06-22](https://neuralink.com/updates/datarepo/).
- [D2] [Neuralink open-source datarepo](https://github.com/neuralinkcorp/datarepo) 및 [공식 문서 README](https://github.com/neuralinkcorp/datarepo/blob/main/docs/README.md).
- [D3] [Neurodata Without Borders](https://nwb.org/about-nwb/).
- [D4] [NWB community: DANDI](https://nwb.org/tools/community/dandi/).
- [D5] [Neuralink Updates, 2026-10-01 pretraining 발표 목록](https://neuralink.com/updates/).

공개 기능 설명과 자체 테스트에 기반한 분석이며 실제 회사 운영 데이터·코드·배포 구성을 분석한 것이 아니다. 데이터 검증의 핵심은 좋은 결과만 보는 것이 아니라 결측·버전·근거·분모까지 유지하는 것이다.
