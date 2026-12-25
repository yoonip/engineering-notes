# 호스트 검사 및 Cortex-M3 QEMU 실행 기록 | 2026-12-25

Ubuntu 24.04 x86-64에서 rustc 1.100.1 및 Cargo 1.100.1을 사용했습니다. QEMU 버전은 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.20)입니다.

| 항목 | 관측 결과 |
|---|---|
| Debug 호스트 검사 | 3/3 PASS |
| Release 호스트 검사 | 3/3 PASS |
| Clippy 호스트 경고 금지 | PASS |
| ARM Thumb ELF 링크 | PASS |
| ELF Machine | ARM |
| ELF entry point | 0x57 |
| 벡터 테이블 첫 두 워드 | 0x20010000, 0x00000057 |
| QEMU 정상 실행 | 종료 코드 0, 정상 로그 확인 |
| QEMU 주입 실행 | 종료 코드 1, QEMU_INTEGRITY_FAIL 확인 |
| 부정 사례 종합 판정 | QEMU_NEGATIVE_CASE_REJECTED |

```text
Machine: ARM
Entry point address: 0x57
Hex dump of section '.vector_table':
0x00000000 00000120 57000000 41000000 41000000
QEMU_RESET_ENTERED
QEMU_CRC_AND_FRAME_PASS
QEMU_FIRMWARE_PASS
QEMU_RESET_ENTERED
QEMU_CRC_AND_FRAME_PASS
QEMU_FAULT_INJECTED
QEMU_INTEGRITY_FAIL
QEMU_NEGATIVE_CASE_REJECTED
```

위 값은 실제 검증 로그에서 발췌했습니다. 두 QEMU 실행은 서로 다른 feature 빌드입니다. 실행 파일의 해시를 기록하지 않았으므로 바이너리 동일성까지 주장하지 않습니다. 게시 전 실행 소스와 빌드 설정의 SHA-256은 대조했습니다.

## 검증 소스 SHA-256

```text
43136aebe1b2e6ac9df5cd68fc0d2389cf0161c8f37109da5d5d076ee25919d3  Cargo.toml
347f411ca15c3a6c7a77779be927569e71373ada554a2f9a8880ebcc1670f0be  .cargo/config.toml
cee1bdf98e2d4e6665d139d39615afe7355c9eda795e3194e8317575557d5afa  link.x
044b357722eb8dee0c089456f8d6fcc89b51d98adeef0b90ff36819481e10cea  src/lib.rs
f5e73039bdf61dd02c05b1642a6754adce0c9f8430f7e800b4427dbefc38bdd0  src/main.rs
```

범위: 호스트 테스트와 에뮬레이터의 ARM CPU 실행. 실제 보드 시험, 하드웨어 검증 인증, 타깃 Clippy는 수행하지 않았습니다.
