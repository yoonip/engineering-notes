# C/Rust 양방향 ABI 실행 기록 | 2026-12-25

GitHub-hosted Ubuntu 24.04 x86-64에서 rustc 1.100.1, Cargo 1.100.1 및 호스트 C 컴파일러로 검사했습니다.

| 검사 | 관측 결과 |
|---|---|
| Debug 통합 검사 | 10 passed, 0 failed |
| Release 통합 검사 | 10 passed, 0 failed |
| Clippy 경고 금지 | PASS |
| Rust staticlib 생성 | PASS |
| nm 공개 심벌 | rust_bit_errors, rust_bound_end 확인 |
| C17 프로그램 링크 및 실행 | C_CALLER_RUST_RANGE_AND_BUFFER_PASS |

C 독립 기준 함수와 Rust count_ones의 비교는 낮은 16비트, 높은 16비트, 반복 16비트 패턴을 각각 65,536회 수행합니다. 총 196,608회는 개별 비교 횟수이며 196,608개의 서로 다른 32비트 입력이라는 의미는 아닙니다. 각 프로파일에서 동일한 10개 테스트 함수를 실행했습니다.

검증 범위는 네이티브 x86-64 호스트의 ABI 및 소프트웨어 계약입니다. 타깃 MCU의 ABI나 장치의 실제 메모리 접근은 검증하지 않았습니다.

## 소스 SHA-256

```text
bc18ec1e66e3af20ba8810331eda674d34491fc9a37df6fee03409ebd625ca57  Cargo.toml
d2e8cc26cbd862997ddafaecbf2a38de52208d6c4f59cff0df03eb76ff1ee043  build.rs
3b1bc62aad5cac72557fced7a3a08732b3a380c0a77f89169a97332e1c4631cc  src/lib.rs
c2fc78c56cc5e79ee4c6e632c626bf8419c86e2a2e5b1111f789a23feef49b23  tests/abi.rs
97c8817c83c06c829c29d7d9a2a6bc0840f246504ad8f65d0d0f26a97d6faf70  c/reference.c
9212f62e785917348927c84fdc558f332d39652e0b8b5948fe8478d73ef8f33e  c/validation.h
b9beeeccd5ac97fabad321f6999048207ec2dedddd67d329b060f9cae9b2d0a8  c/caller.c
```

[기계 판독 기록](VALIDATION.json)
