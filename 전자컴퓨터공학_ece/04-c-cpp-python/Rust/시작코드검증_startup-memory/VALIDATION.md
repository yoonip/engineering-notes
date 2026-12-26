# Cortex-M 시작 코드와 RAM 검사 실제 실행 | 2026-12-26

Ubuntu 24.04 x86-64 GitHub-hosted runner, rustc 1.100.1, Cargo 1.100.1, QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.20). 타깃 thumbv7m-none-eabi, QEMU lm3s6965evb.

| 항목 | 관측 |
|---|---|
| Debug 호스트 단위 검사 | 3/3 PASS |
| Release 호스트 단위 검사 | 3/3 PASS |
| 호스트 Clippy -D warnings | PASS |
| 정상 ARM ELF | 링크 및 QEMU 실행 성공 |
| skip_data | exit 1, DATA_INIT_FAIL |
| skip_bss | exit 1, BSS_INIT_FAIL |
| inject_ram | exit 1, RAM_VERIFY_FAIL |

```text
Machine: ARM
Entry point address: 0x41
LOAD 0x020000 0x20000000 0x00000604 0x00004 0x00004 RW 0x10000
LOAD 0x020004 0x20000004 0x20000004 0x00000 0x00084 RW 0x10000
__data_start 20000000
__data_end   20000004
__bss_start  20000004
__bss_end    20000088
__data_load  00000604
STARTUP_RUST_ENTERED
DATA_COPY_PASS
BSS_ZERO_PASS
RAM_PATTERN_PASS
STARTUP_MEMORY_PASS
STARTUP_VARIANT_VERIFIED normal exit=0
STARTUP_VARIANT_VERIFIED skip_data exit=1
STARTUP_VARIANT_VERIFIED skip_bss exit=1
STARTUP_VARIANT_VERIFIED inject_ram exit=1
```

위 심벌은 readelf 출력에서 이름과 값을 정리했습니다. 세 결함 빌드는 기대한 진단을 확인했고 정상 PASS marker가 없는 것을 검사했습니다. 각 실행 직전의 실제 ELF 해시도 확인했습니다. 파일 자체의 보관이나 다운로드 링크를 제공한 것은 아닙니다. 향후 빌드의 해시는 환경·링커·경로 등에 따라 달라질 수 있습니다.

## 실제 실행 ELF SHA-256

```text
f66e4ec7c635b28fd814f3cbf6b5247e73c3611d7cadb04c8515225bf96ee7a4  normal
b1e854025c300d8ab787cc2549b89eb2ac9daaa4314536ac41eb9c943637f555  skip_data
df2a93c317cad180b4c820c2f470bd9042b87e63b9491bc218ee7b2900061041  skip_bss
0c89b63ab4a68c89d58fae8c7ab1558ef1acf1aa0a609b5e3c55dff59334eb53  inject_ram
```

## 검증 소스 및 설정 SHA-256

```text
e8ae715ca1de1a9d77a834391771ce1c33ad552e230e929f95ac84947ecfc44f  Cargo.toml
347f411ca15c3a6c7a77779be927569e71373ada554a2f9a8880ebcc1670f0be  .cargo/config.toml
070766bc011111d9f95307a8e207e4ba282c82f9943d9184a2dc5787d1f1443b  link.x
000dbe1af943ffaa8223c27be12222156f7fc30cab06667c6848cbc9429c6d2c  src/lib.rs
2134e2af55150f4953b4b452fe096363ac9a12d20482e3e1e7674afd1f286e32  src/main.rs
```

공개 게시 전 다섯 소스/설정 파일의 바이트를 로그의 SHA-256과 대조했습니다. 검증 범위는 호스트 참조 모델 및 QEMU ARM CPU 실행이며 물리 보드, DRAM 실측, 전기적 결함, 생산 MBIST 인증은 수행하지 않았습니다.
