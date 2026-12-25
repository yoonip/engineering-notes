# 실제 호스트 검사와 타깃 빌드 기록 | 2026-12-25

GitHub Actions Ubuntu 24.04 x86-64, rustc 1.100.1, Cargo 1.100.1. 첫 실행에서는 두 곳의 수동 나머지 기반 패리티 표현에서 Clippy 권고가 발생하여 is_multiple_of로 바꾸고 문서와 소스를 함께 수정했습니다. 최종 실행은 모두 통과했습니다.

| 검사 | 관측 결과 |
|---|---|
| cargo test --offline | 50 passed, 0 failed |
| cargo test --offline --release | 50 passed, 0 failed |
| cargo clippy --offline --all-targets -- -D warnings | PASS |
| thumbv7em-none-eabihf | 빌드 PASS, ELF Machine: ARM |
| aarch64-unknown-none | 빌드 PASS, ELF Machine: AArch64 |
| riscv32imac-unknown-none-elf | 빌드 PASS, ELF Machine: RISC-V |

실제 로그에서 `TARGET_OBJECT_PASS` 3건을 확인했습니다. 공개 게시 전에 소스 6개 파일의 SHA-256을 원본 로그의 값과 비교하고 각 장의 코드 및 검사 블록을 검증 소스와 대조했습니다. 동일한 테스트를 두 프로파일에서 실행했습니다. 이 결과는 실제 장치 연결 또는 물리 시험을 포함하지 않습니다.

## 실행 소스 SHA-256

```text
a5edd5f10a96837a6fda14ff56dc316afdbdc2d0215c53ab40156ea536eaca6e  Cargo.toml
1fe2b496d71c50259077f877c0b2cf8c0e16a8a4cd19f27cc0599fa45ce8ca34  src/ch01.rs
0bcc70cb069f72f8307ebd72fac02084cd30360a699ec19a8f92f08a7e363c37  src/ch02.rs
9881a3bca99840d70a283fce1f56ae99c1a7958e43aaca9807a53cb006e9e65d  src/ch03.rs
6c332bc1e55c1a28d2f1bbe71a65dd4108a1071c5ad5ab99b992bfe7714eeb4a  src/ch04.rs
33175a13cfcfc5e29da170ffc3fca31ef0dd83a98ea393afecafe876925fdfb0  src/lib.rs
```

[기계 판독 결과](VALIDATION.json)
