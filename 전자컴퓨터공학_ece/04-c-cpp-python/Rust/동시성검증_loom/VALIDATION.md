# Loom 모델 검사 실행 기록 | 2026-12-25

GitHub-hosted Ubuntu 24.04 x86-64, rustc 1.100.1, Cargo 1.100.1, Loom 0.7.2. 실제 Debug와 Release 실행 및 Clippy 결과를 확인했습니다.

| 테스트 | 목적 | 관측 |
|---|---|---|
| release_acquire_publication | 정상 공개 순서 | PASS |
| relaxed_publication_mutant | stale payload의 반례 | 지정 assertion 검출 |
| atomic_claim_single_owner | 하나의 원자적 소유권 획득 | PASS |
| split_load_store_claim_mutant | 중복 획득 반례 | 지정 assertion 검출 |
| reset_and_completion_are_serialized | 완료/취소 상태 보존 | PASS |

```text
running 5 tests
assertion `left == right` failed: stale published payload
assertion `left == right` failed: double claim
test result: ok. 5 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

Release의 동일한 5개 검사 및 `cargo clippy --locked --all-targets -- -D warnings`도 성공했습니다. 두 panic은 의도적 오류 검출입니다. 실제 장치의 타이밍·동기화 또는 완전한 형식 증명은 아닙니다.

## 검증 소스와 의존성 SHA-256

```text
c4211369a62b45a32f4c04c12038d31d72cc2706bd61f3af6913e1f932eb723e  Cargo.toml
ea079ea93e9012a14ddae931e4014031e01ec424c4ef0d527aeacb28201c0081  Cargo.lock
fd21f9c7ec775378c9e2f0d1d37dd75ab4c589741bb1787ab3275fb0908452de  src/lib.rs
6a3ddf4a9bcb8ded34056f05140c56746b33565fbaca529a1b87ddd626641779  tests/ordering.rs
```

로그에서 추출한 Cargo.lock을 SHA-256으로 대조한 뒤 게시했습니다.
