# 검증 증거 검사기 실행 기록 | 2026-12-26

GitHub-hosted Ubuntu 24.04 x86-64, rustc/Cargo 1.100.1. serde 1.0.219, serde_json 1.0.140, sha2 0.10.8과 실제 생성한 Cargo.lock을 보존했습니다.

| 검증 | 관측 결과 |
|---|---|
| Debug 통합 테스트 | 14/14 PASS |
| Release 통합 테스트 | 14/14 PASS |
| Clippy -D warnings | PASS |
| 독립 Python hashlib 증거 | Rust SHA-256 검증 성공 |
| PASS manifest | 종료 코드 0, passed=3 |
| FAIL manifest | 종료 코드 1, failed=1 |
| INCOMPLETE manifest | 종료 코드 2, missing=1 |
| 같은 크기로 로그 변경 | 종료 코드 3, DigestMismatch |
| INVALID 정상 보고서 출력 방지 | stdout 빈 파일 확인 |

```text
"status": "PASS"
"passed": 3
"status": "FAIL"
"failed": 1
"status": "INCOMPLETE"
"missing": 1
INVALID DigestMismatch("BOOT.log")
EVIDENCE_FOUR_WAY_CLASSIFICATION_PASS
```

합성 fixture의 결과이며 실제 보드가 PASS했다는 뜻은 아닙니다. 로그의 무결성을 검증했지만 manifest 인증이나 로그의 의미적 정확성을 보장하지 않습니다. 아래 소스 및 lock SHA-256을 실행 로그와 대조했습니다.

```text
680e14a6a2991e58cf06cbd1ade51538f44784f78471bbf754ab98c079e6ada5  Cargo.toml
7c2cca3059e6aaa7fe60dcd6b0073983410383a1ba8a84274e53b84fb6a0f0fd  Cargo.lock
46dcf4ca0294f8efffbbf78e8c33e1634da1f94be73f31e4062a1489f41f60bd  src/lib.rs
3fb647f680f4129cd5b49428dd2f397ffbd622fa1ec80b6bd1c72075b65902fb  src/main.rs
3a8b794f4c5b48f9ab5a32d602c0eb31880ac9d726f495a318c8f3d6b6733e5e  tests/audit.rs
f704a05910fdfaccaf2a93741716ec75294129e1fb1622b8bd0fb7a906814d61  tools/generate_demo.py
```
