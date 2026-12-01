# 기업 조사 실행 로그와 게시 결과 확인 | Troubleshooting and verifying company research runs

자동 조사는 GitHub에서 `research`와 `publish` 작업을 실행합니다. `research`는 공개 원문을 수집해 모델 출력과 인용 근거를 검사합니다. `publish`는 준비된 결과 목록을 받아 변경 파일을 커밋합니다. 실제 게시 여부는 게시 작업의 `analyses_published`와 커밋에 포함된 본문 파일로 확인합니다.

## 실행 결과 읽기

1. [신생기업 원문 조사와 자동 분석](https://github.com/yoonip/engineering-notes/actions/workflows/emerging-company-research.yml)에서 해당 실행의 시각과 커밋을 확인합니다.
2. `research`와 `publish` 중 실패한 작업을 열고 가장 먼저 실패한 단계의 로그를 확인합니다. 뒤이어 건너뛴 단계는 앞 단계의 결과에 의존할 수 있습니다. [GitHub Actions 실행 로그](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs)
3. 실행 요약의 Artifacts에서 `emerging-company-research`를 받습니다. 워크플로는 아티팩트 보존 기간을 7일로 설정합니다. [GitHub Actions 아티팩트 다운로드](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts)

| 아티팩트 파일 | 확인할 항목 |
| --- | --- |
| `execution.json` | 단위 테스트, 모델 설치, 실제 JSON 응답 확인, 조사 단계의 실행 결과를 확인합니다. |
| `runtime/prepare.log` | 모델 및 실행 파일의 다운로드 오류, 재시도, SHA-256 검사 결과를 확인합니다. |
| `runtime/provenance.json`, `runtime/server-tail.log` | 파일이 있으면 고정한 모델·런타임의 버전과 서버 기동 로그를 확인합니다. |
| `result.json` | 실행 상태, 원문 확인 수, 분석 시도, 후보별 보류 사유, 본문 준비 수를 확인합니다. |
| `audits/`의 후보별 JSON | 수집 원문의 식별자·해시, 최초 검사 오류, 재작성 여부, 모델 검토 결과를 확인합니다. 도달하지 않은 단계의 값은 없을 수 있습니다. |
| `manifest.json` | 게시 대상 경로와 조사 시점의 파일 해시를 확인합니다. |

## 오류별 확인 순서

| 로그 또는 상태 | 확인과 대응 |
| --- | --- |
| 모델 다운로드의 HTTP 504, 429 또는 기타 5xx | `runtime/prepare.log`에서 다운로드 재시도 횟수를 확인합니다. 일시적 응답 오류나 연결 중단은 최대 세 번 시도합니다. 고정한 크기·SHA-256 검사에 실패하면 원본 파일과 설정을 대조합니다. |
| `runtime_error` | 모델 서버 기동과 실제 JSON 응답 확인 결과를 먼저 확인합니다. 후보별 감사 기록의 단계가 `generating`, `repairing_draft`, `second_model_review` 중 어디인지 대조합니다. |
| `model_format_error`, 잘린 응답 또는 한국어 제목 검사 오류 | 실제 응답의 JSON 키·자료형·한국어 제목을 명세와 대조합니다. 한국어로 작성할 필드와 식별자 형식은 시스템 메시지에도 설명합니다. llama.cpp b12032에서 응답 명세는 생성 문법으로 변환되며 프롬프트에 자동으로 들어가지 않습니다. [llama.cpp b12032의 JSON 명세 안내](https://github.com/ggml-org/llama.cpp/blob/b12032/grammars/README.md#json-schemas--gbnf) |
| `source_unavailable`, `Source exceeds byte limit` | 후보별 감사 기록의 원문 URL과 원문 접근 제한을 확인합니다. 원문 응답 한도는 2,000,000바이트입니다. 홈페이지가 크거나 접근을 제한하면 해당 회사가 공개한 간결한 제품 문서와 대학·투자기관 원문을 확인합니다. |
| `rejected`, 인용 불일치 또는 사실 설명 부족 | `stage`와 `reason`을 확인합니다. `initial_validation_error`와 `repair_attempts`가 있으면 첫 검사에 실패한 초안을 한 번 다시 작성한 기록입니다. 최종 초안의 인용이 각 원문에 실제로 있으며 관련 주장을 뒷받침하는지 확인합니다. |
| `Destination changed since research` | 조사 시작 시점과 게시 직전의 파일 해시가 달라졌습니다. 최신 `main`에서 새 조사 실행을 시작해 게시 목록과 해시를 다시 만듭니다. |

## 실행 사례

2026년 12월 2일(한국시간) 실행은 원문 목록 3곳을 확인한 뒤 5곳의 기업을 분석하려고 시도했습니다. 후보 하나의 본문이 한국어 검사에서 `model_format_error`로 처리됐고 나머지 후보들도 설명 길이 또는 원문 크기 제한을 통과하지 못했습니다. `result.json`의 상태는 `operational_failure`, 본문 준비 수는 0입니다. 이후 `publish`는 조사 상태 파일을 커밋했습니다. 이처럼 두 작업의 결과가 다를 때는 최초 오류와 게시 커밋의 변경 파일을 함께 확인합니다. [실행 46679135174](https://github.com/yoonip/engineering-notes/actions/runs/46679135174), [상태 커밋 08678cd2](https://github.com/yoonip/engineering-notes/commit/08678cd2)

같은 날 수정본으로 수동 재검사한 실행은 원문 목록 3곳을 확인하고 후보 두 곳을 시도했습니다. 한 곳은 모델이 사업 단계의 근거가 부족하다고 판단했고, 다른 한 곳은 대상 사이트의 `robots.txt` 정책으로 원문을 가져오지 못했습니다. 두 작업은 성공했고, 결과에는 `no_publishable_analysis`, 운영 오류 0건, 준비된 본문 0건이 기록됐습니다. 상태 파일을 갱신한 경우입니다. [실행 46741792429](https://github.com/yoonip/engineering-notes/actions/runs/46741792429), [상태 커밋 76dfb2f5](https://github.com/yoonip/engineering-notes/commit/76dfb2f5)

## 수동 재검사와 게시 확인

1. 수정 커밋이 `main`에 반영된 것을 확인하고 해당 워크플로의 Run workflow에서 `main`을 선택합니다. `limit`은 우선 `1`로 설정합니다. [GitHub Actions 수동 실행](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)
2. 대기 중인 후보를 다시 검사할 때는 `retry_company`에 기존 기업 ID를 입력합니다. 예를 들어 `example-robotics`처럼 영문자·숫자·하이픈으로 구성한 ID를 사용합니다. 이 입력은 지정한 후보의 대기 기간에만 적용됩니다. 해당 후보는 수집·중복·근거·모델 검토를 거칩니다. 후보를 찾지 못하면 새로 등록하거나 검색 범위를 바꾸지는 않습니다.
3. 조사 결과만 확인할 때는 `publish`를 끕니다. `prepared_analyses`가 1 이상이면 검사를 통과한 본문이 준비됐다는 뜻입니다. 실제 게시를 확인하려면 `publish`를 켠 실행에서 `publish` 작업 결과를 확인합니다.
4. `analyses_published`가 1 이상이면 로그의 `sha`에 연결된 커밋을 열어 `자동분석_auto-research/날짜/` 아래 새 본문과 기업 목록 링크를 확인합니다. `state_only`가 참이고 `analyses_published`가 0이면 조사 상태가 저장된 경우입니다. 변경 파일이 전혀 없으면 커밋도 생성하지 않습니다.
5. `no_eligible_candidates`는 새 후보가 없거나 재시도 대기 중인 상태입니다. `no_publishable_analysis`는 수집이나 검토는 완료했으나 게시 기준에 맞는 글을 확보하지 못한 상태입니다. 실행 결과가 `partial_success`이면 일부 결과물을 준비했고 실행 오류도 남아 있습니다. `operational_error_count`와 후보별 오류 목록을 함께 봅니다.

[수집·검사·게시 코드 안내](README.md)
