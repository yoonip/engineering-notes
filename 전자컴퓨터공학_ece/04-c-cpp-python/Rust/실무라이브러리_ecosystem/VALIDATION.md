# 실제 실행 검증

2026-12-25, Ubuntu 24.04 x86-64, rustc 1.100.1, Cargo 1.100.1. 실제 GitHub Actions 실행에서 Debug 30/30, Release 30/30, Clippy `-D warnings` 성공을 확인했습니다. 동일한 30개 테스트를 두 프로파일에서 실행했습니다. 원본 로그는 소유자가 접근할 수 있는 검증용 저장소에 있습니다. 공개 자료에는 검증 소스와 로그의 Cargo.lock을 동일한 SHA-256으로 보존했습니다. 외부 채점 사이트 제출이나 물리 장치 시험이 아닙니다.

## 실행 로그에서 확인한 SHA-256

```text
971c43ed471229d6f7bd6b91fa13caa796a8ddf19f55172650b8117f9fce31ef  Cargo.toml
24a31a47c9eeb594ebb62d669359d4be9fde8bc06280dde26f3fd0c9ee1ec8d9  Cargo.lock
cdb906aa0bdd58afea7d375ae4325acc9e18ea50c12aae762e654b465338866f  src/lib.rs
61bf7eedae636d0e5b4a55b9a2c9428b0689e16f0a2057c8c31a85f242b500d7  src/topics.rs
```

## 재현

```bash
cargo test --locked
cargo test --locked --release
cargo clippy --locked --all-targets -- -D warnings
```
