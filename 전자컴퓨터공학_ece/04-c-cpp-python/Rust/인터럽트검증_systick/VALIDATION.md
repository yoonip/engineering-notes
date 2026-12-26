# Cortex-M SysTick 실제 실행 | 2026-12-26

Ubuntu 24.04 Linux x86-64 GitHub-hosted runner, rustc/Cargo 1.100.1, QEMU 8.2.2. target thumbv7m-none-eabi, QEMU lm3s6965evb. 호스트 단위 검사는 Debug/Release 각각 2개 통과, Clippy 경고 금지 통과.

| 펌웨어 빌드 | 실제 관측 | 종료 코드 |
|---|---|---:|
| normal | SYSTICK_IRQ_COUNT_3_PASS | 0 |
| no_tickint | SYSTICK_IRQ_TIMEOUT | 1 |
| wrong_vector | SYSTICK_UNEXPECTED_HANDLER | 2 |

```text
Machine: ARM
Entry point address: 0x41
0x00000000 00000120 41000000 61000000 61000000
0x00000010 61000000 61000000 61000000 61000000
0x00000020 61000000 61000000 61000000 61000000
0x00000030 61000000 61000000 61000000 77000000
SYSTICK_TEST_ENTERED
SYSTICK_IRQ_COUNT_3_PASS
SYSTICK_VARIANT_VERIFIED normal exit=0
SYSTICK_TEST_ENTERED
SYSTICK_IRQ_TIMEOUT
SYSTICK_VARIANT_VERIFIED no_tickint exit=1
SYSTICK_TEST_ENTERED
SYSTICK_UNEXPECTED_HANDLER
SYSTICK_VARIANT_VERIFIED wrong_vector exit=2
```

위 내용은 실제 readelf 벡터 덤프와 CI 출력에서 발췌했습니다. 정상 ELF의 SysTick 심벌 값 0x77과 vector slot 15의 값을 대조했습니다. 두 결함 빌드에서 정상 PASS marker가 없음을 CI가 확인했습니다. 에뮬레이터에서 실제 CPU 예외를 실행했으며 물리 보드 시험은 아닙니다.

## 실행 ELF SHA-256

```text
cff5363043eee07c8d2f48cd03fd179c8caa59a588cc81334bdc53904b74fb7a  normal
dc2ac17112d5e9e573150ad10a148a74d622cc677a21b31c0ba41d33dcc1ffcc  no_tickint
06edd28dd40f80d7378638a84406e2087feeec1dc773b8c40f08906de7a86383  wrong_vector
```

실행 바이너리 해시를 기록한 것이며 바이너리 파일 자체를 보관·공개하지는 않았습니다.

## 실행 소스 및 빌드 설정 SHA-256

```text
2f0a6916c2d14df7e8b1b0b4ae57bf8ee64032258152232bf70d2ee69803eb7d  Cargo.toml
347f411ca15c3a6c7a77779be927569e71373ada554a2f9a8880ebcc1670f0be  .cargo/config.toml
b5329860e3d393b4ce4451df9e7201c9e57c54113ea5b4a7523bd1914553f483  link.x
0d66e532dbf58aa89ea2ee7574f234bd6f3a9861672fed58f970c0912eb17f85  src/lib.rs
88e41173e95e260ca38287677af04b5ed28f1864068dbf9573167a1c98f589e3  src/main.rs
```

공개 소스 5개의 해시를 최종 성공 로그와 일치시켰습니다.
