# Rust 검증 증거 무결성 및 완결성 검사

[전체 Rust 과정](../README.md) · [실제 검증 기록](VALIDATION.md) · [실행 코드](src/lib.rs) · [테스트](tests/audit.rs)

[실제 명령 실행과 통합 증거 검사](PIPELINE.md)에서는 ELF·PCIe 분석기를 실행한 로그를 독립적으로 해시하고 이 검사기로 판정합니다. [추가 실행 기록](PIPELINE-VALIDATION.md)을 함께 제공합니다.

## 1. 문제 정의

검증 시스템에서 시험 결과의 PASS와 증거의 유효성은 서로 다른 문제입니다. 실제 로그가 누락되거나 다른 실행의 결과가 섞이고, 일부 시험만 실행했는데 전체 PASS로 집계되는 경우를 방지해야 합니다.

이 도구는 미리 정한 시험 계획, 결과 manifest, 로컬 증거 파일을 입력으로 받아 실행 ID, 시험 집합, 각 파일의 길이와 SHA-256, 실행 상태를 검사합니다. Rust의 Result와 enum, 엄격한 JSON schema, 스트리밍 해시, 안전한 경로 제한을 실제 CLI에 연결합니다.

```mermaid
flowchart LR
    A[Expected test plan] --> D[Schema and coverage checks]
    B[Result manifest] --> D
    C[Local evidence files] --> E[Byte count and SHA-256]
    D --> E
    E --> F{Valid evidence set?}
    F -->|No| G[INVALID / exit 3]
    F -->|Yes| H[Aggregate result]
    H --> I[PASS / exit 0]
    H --> J[FAIL / exit 1]
    H --> K[INCOMPLETE / exit 2]
```

## 2. 입력 계약

시험 계획 예시:

```json
{
  "schema": 1,
  "run_id": "run-01",
  "required": ["BOOT", "DMA", "AXI"]
}
```

결과 manifest는 같은 schema와 run_id를 사용합니다. cases의 각 항목은 id, status, evidence를 갖습니다. evidence는 파일 경로, 바이트 수, 소문자 64자리 SHA-256 문자열입니다. 예제 파일의 해시는 실제 파일로부터 생성해야 하므로 임의의 값을 사용하지 않습니다. [Python 생성기](tools/generate_demo.py)는 합성 데이터와 실제 해시를 작성합니다.

| 규칙 | 이유 |
|---|---|
| schema와 run_id 일치 | 다른 실행 또는 포맷 혼입 방지 |
| 비어 있지 않은 required | 빈 계획을 PASS로 오인하지 않음 |
| ID 중복 및 계획에 없는 ID 금지 | 재실행 결과의 임의 병합 및 추가 항목 방지 |
| PASS/FAIL/ERROR의 증거 필수 | 실행했다고 표시한 항목의 파일 검증 |
| SKIP은 증거 없음 | 미실행 상태를 명확하게 표시하는 이 도구의 정책 |
| 증거 경로 중복 금지 | 이 예제는 시험별 독립 로그 경로를 요구함 |
| 파일 길이 및 SHA-256 일치 | 잘림 및 같은 크기의 바이트 변경을 검출 |
| 상대 경로, 정상 컴포넌트, symlink 거절 | 로컬 snapshot 밖으로의 경로 이탈 위험 감소 |

manifest는 최대 1MiB, 증거 파일은 각각 16MiB, 선언된 전체 증거는 64MiB, 시험은 최대 4,096개입니다. SHA-256은 8KiB 버퍼로 스트리밍 계산합니다. 파일의 길이 확인과 해시 계산은 서로 다른 검증입니다. 동일한 크기라도 내용이 다르면 거절됩니다.

## 3. 판정의 의미

| 종료 코드 | 의미 | 판정 기준 |
|---:|---|---|
| 0 | PASS | 유효한 증거와 필수 시험 전부 PASS |
| 1 | FAIL | 유효한 결과 중 FAIL 존재 |
| 2 | INCOMPLETE | FAIL은 없지만 SKIP, ERROR 또는 필수 시험 누락 |
| 3 | INVALID | schema, run ID, 입력, 파일, 길이 또는 digest 불일치 |

FAIL과 미완료 항목이 함께 있으면 FAIL을 반환하고 각각의 개수를 보고서에 남깁니다. manifest 또는 증거 자체의 검증 오류는 INVALID이며 정상 종합 보고서를 출력하지 않습니다. 결과의 출력 순서는 계획에 있는 순서입니다.

## 4. 코드 읽기

- [src/lib.rs](src/lib.rs)의 Plan/Results는 serde의 deny_unknown_fields로 정의합니다. 알 수 없는 JSON 필드를 조용히 무시하지 않습니다.
- audit는 계획 ID의 집합과 결과 ID의 map을 구성하고, 각 항목의 정확한 대응 관계를 확인합니다. 중복의 경우 나중 값을 덮어쓰지 않고 에러를 반환합니다.
- evidence_path는 상대 경로의 정상 컴포넌트만 허용하고 symlink를 거절합니다.
- verify_file은 크기 상한과 파일 종류를 확인하고 SHA-256을 계산합니다. 결과 파일이 한 바이트라도 변경되면 DigestMismatch가 발생합니다.
- [src/main.rs](src/main.rs)는 결과 보고서를 JSON으로 출력하며 종료 코드를 CI가 구분할 수 있게 합니다.

## 5. 검증 및 실행

```bash
cargo test --locked
cargo test --locked --release
cargo clippy --locked --all-targets -- -D warnings
cargo build --locked --release

work=$(mktemp -d)
python3 tools/generate_demo.py "$work/demo"
bin=target/release/rust_evidence_verifier
root="$work/demo"
"$bin" "$root/plan.json" "$root/pass.json" "$root/evidence"
"$bin" "$root/plan.json" "$root/fail.json" "$root/evidence"
"$bin" "$root/plan.json" "$root/incomplete.json" "$root/evidence"
```

두 번째와 세 번째 실행은 각각 코드 1, 2를 반환해야 합니다. 모든 입력은 실제 장치 로그가 아닌 합성 테스트 fixture입니다.

별도 테스트에서는 정상, 실패+누락, SKIP/ERROR, 필수 시험 누락, 동일 크기 변경, 잘린 로그, 누락된 파일, 증거 descriptor 누락, 중복/계획에 없는 ID, 실행 ID/schema 불일치, 경로 이탈, symlink, 경로 중복, 잘못된 hash 및 크기 상한을 검증합니다.

## 6. 실무에서 반드시 구분할 것

SHA-256 일치는 주어진 manifest와 파일의 무결성 관계를 확인합니다. manifest가 신뢰할 수 있는 주체가 작성했음을 인증하지 않으며, 로그 안의 PASS 문구가 실제 시험의 성공이라는 사실도 증명하지 않습니다. 실무에서는 계획 및 결과 manifest의 신뢰된 출처, 서명 또는 인증, 실행 시간, 장치 ID, 바이너리 식별자, 판정기 버전과 변경 이력을 연결해야 합니다.

이 도구는 검증 동안 변경되지 않는 로컬 디렉터리를 전제로 합니다. 경로 검사와 open 사이의 경쟁을 막는 운영체제 수준의 sandbox가 아닙니다. hardlink, mount point, 상위 경로, 악의적 동시 수정에 대한 완전한 격리도 제공하지 않습니다. 신뢰하지 않는 원격 아카이브의 압축 해제 도구나 공격자와 동시에 사용하는 디렉터리 보안 검증기로 사용하지 않습니다. 신뢰된 로컬 snapshot의 자동 시험 증거를 감사하는 제한된 구현입니다.

## English

This tool checks run identity, required test coverage, file length, and SHA-256 against a strict local evidence manifest. It separates passing, failing, incomplete, and invalid outcomes. The integrity check does not authenticate the manifest or establish the truth of the test result. Tests use generated fixtures, not physical device logs.
