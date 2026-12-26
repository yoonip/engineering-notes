# ELF 및 PCIe 오프라인 분석 실제 검증 | 2026-12-26

Linux x86-64 GitHub-hosted Ubuntu 24.04, rustc 1.100.1, Cargo 1.100.1, GNU readelf 2.42.

| 항목 | 결과 |
|---|---|
| Debug ELF / PCIe | 7/7, 9/9 PASS |
| Release ELF / PCIe | 7/7, 9/9 PASS |
| Clippy 경고 금지 | PASS |
| 실제 ELF64 PT_LOAD | GNU readelf와 4행 일치 |
| 실제 ELF32 PT_LOAD | GNU readelf와 3행 일치 |
| 합성 PCIe snapshot | PASS/FAIL/INCOMPLETE 및 종료 코드 확인 |

```text
ELF class=Elf64 machine=62 entry=0x401020 loads=4
LOAD 2e38 403e38 403e38 1dc 408 6 1000
READELF_LOAD_ROWS_MATCH 4
ELF class=Elf32 machine=3 entry=0x8049000 loads=3
LOAD 2000 804a000 804a000 4 44 6 1000
READELF_LOAD_ROWS_MATCH 3
ELF32_ELF64_REFERENCE_MATCH
PCI 1234:5678 class=020000 command=0006
BAR Mem64 { slot: 0, address: 6442450944, prefetch: true }
LINK Some(Link { speed_code: 3, width: 4, max_speed_code: 4, max_width: 8 })
STATUS Pass
STATUS Fail
NEW_AER uncorrectable=0x00000000 correctable=0x00000040
FAIL link speed regressed
FAIL link width regressed
FAIL new correctable AER status
STATUS Incomplete
INCOMPLETE AER snapshot missing
PCI_SNAPSHOT_CLASSIFICATION_PASS
```

검사에 사용한 ELF 파일은 실제 C compiler/linker 및 assembler/linker의 생성물입니다. 실행 파일의 직접 실행, 실물 장치 접근, 실제 PCIe AER 사건의 재현은 수행하지 않았습니다. 합성 덤프의 값은 독립 Python 생성기에서 정의한 입력입니다. 아래 소스의 SHA-256을 게시 전 대조했습니다.

## 소스 및 fixture 생성기 해시

```text
0f8ab5f9096383c94de09988b388b33d61c870f842a80ac35febd2e660e508b3  Cargo.toml
b1108946c1387f7cd6162217e9d7f82234b7edee408b7e4c00c33302749feee3  src/elf.rs
a437c69dd8c6f9fddaac048d2339745551560ac5e631a7868520cd1a90df732b  src/lib.rs
3046209100076721a3656ea9cc08f7af29bafe38e8b495b36dfd75965daaf599  src/main.rs
db16db2c90f7953bf73b55ac596b9dd04a73e304d2aabbda644da8629f4537e1  src/pcie.rs
2e68ba3cb6ffae32e876cd6fd9d91c63af5189ca59c97f4740d6c634b598f693  tests/elf.rs
009dacc68e5dfe28b48535548cbd9d76b78dced27acc97b1103acaa0bbb2ba52  tests/pcie.rs
f7b8396cdddf28449ba8d250e4c8a1315cca369aa55a2eed388f5dfd05aaf39a  tools/compare_readelf.py
2a0c8adbf691b04a5a418246ccc7e053b4e04b3516549f30bc83aa4349150e6d  tools/generate_fixtures.py
e0599342a64cb492b2c5e6a6bd3aec45a6a284777ed8eb23a79dd28eaf970c3f  fixtures/sample.c
ca4ca8318137f725e6f3653919e68ac80e6b7efc6c9922922f2510b749492b6c  fixtures/sample32.s
```
