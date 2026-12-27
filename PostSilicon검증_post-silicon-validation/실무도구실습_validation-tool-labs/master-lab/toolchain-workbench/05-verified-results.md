# 05. Toolchain Workbench 실제 실행 결과 (2026-12-27)

[목차](README.md) · [실행 코드](run_workbench.py)

## 환경

x86-64 Linux container에서 GCC 14.2.0, Clang 17.0.0, CMake/CTest 3.31.6, Ninja 1.12.1, GNU Make 4.4.1, GNU Binutils 2.44, LLD 17.0.0, Git 2.47.3, Python 3.13.5를 확인했다. LLVM tools와 gcov도 실행했다. PATH에 GDB/OpenOCD/QEMU, Icarus/Verilator/Yosys, arm-none-eabi-gcc, aarch64-linux-gnu-gcc가 없어 이번 배치에서 실행하지 않았다. Clang cross-target backend로 빌드한 결과다. 별도 패키지 설치·실물 연결은 하지 않았다.

| 항목 | 실제 결과 |
| --- | --- |
| 전체 실행 및 계약 검사 단계 | 79/79 PASS |
| GCC+Ninja+gcov CTest | 3/3 PASS |
| Clang+Make+LLVM coverage CTest | 3/3 PASS |
| Clang+Ninja+ASan/UBSan CTest | 3/3 PASS |
| 2-thread FIFO | 각 구성에서 100,000 packet (총 300,000 전달 검사) |
| GCC line coverage | 72/77, 93.51% |
| LLVM line coverage | 89/96, 92.71% |
| LLVM branch coverage | 48/70, 68.57% |
| Cross object + header check | 5/5 |
| synthetic M7 link contract | PASS |
| 의도적 linker ASSERT 실패 | PASS (exit code 1, 예상 오류 메시지) |
| Clang static analyzer | exit 0 |
| 결과 파일 SHA256 재검증 | 235/235 일치 |

79단계에는 version, build configuration, 실행, binary inspection, coverage 처리, ELF 계약 검사 등이 포함된다. 79개 제품 기능 검증을 의미하지 않는다. 100,000 packet 전달은 CPU 스레드 간 host RAM 전달이며 DMA 실측이 아니다. Coverage는 C 소스의 값으로 제품/실리콘 coverage와 다르다.

~~~text
GCC gcov: Lines executed:93.51% of 77
Branches executed:100.00% of 70
Taken at least once:68.57% of 70

LLVM line coverage: 89/96 (92.71%)
LLVM branch coverage: 48/70 (68.57%)

addr2line:
queue_push
.../source/queue_test.c:32

Negative linker:
ld.lld: error: insufficient synthetic stack reserve
~~~

위는 실제 로그 요약이다. 전체 build tree와 235개 raw artifact를 GitHub에 그대로 업로드하지 않고 재현 가능한 source와 축약 기록을 저장한다. 같은 명령을 실행하면 해당 환경에서 새 artifacts를 생성한다.

## 실행 소스 SHA256

| 파일 | SHA256 |
| --- | --- |
| CMakeLists.txt | 344f25a984a9847137ab4708c7fffbf9c3f72be3f7db34d9027bc1ae3b60d64a |
| queue_test.c | f4816306579711f85d27c91ae870150c436f47f5990349860e396d06faf29cc7 |
| core_probe.c | 0a5d03d07b2a475338b8f6e849406abd61aa983da00eb7d4ebcb6ff6b11dcd32 |
| startup_m7.c | 1784d0b5f5931bed19f20d8a30eaea53a6d5ac09d98198f2236018dbdb41f80e |
| vectors_m7.S | 91cb65c809965cec0374562161c8c9e30809e106c6462c2b5c69a4cf38611873 |
| synthetic_m7.ld | e241d377de8a2dcc8d35c22b236a7f1f5b621c661fbc282df32afe1716b11030 |
| run_workbench.py | b3c5f361214019c731c0c0dcb644ac90f9abd4953e891c83fcf2baf5b5852953 |

실제 테스트한 7개 파일의 Git blob ID와 GitHub에 생성한 blob ID가 일치했다. Git blob ID와 파일 SHA256은 다른 식별자다.

## 미실행 범위 및 한계

- 실제 ARM/RISC-V CPU 실행과 architecture compliance, Cortex-M7 startup 실행, QEMU/Renode: NOT_RUN.
- STM32/Zynq probe/JTAG/OpenOCD/GDB 및 flash: NOT_RUN.
- ThreadSanitizer, 모든 thread interleaving, 모든 memory ordering: NOT_RUN/미증명.
- PCIe/DMA, ILA/IBERT, 실물 SerDes/전력/PVT/ATE: NOT_RUN.
- 실제 board의 ROM/RAM, IRQ, clock, cache, memory map 검증: NOT_RUN.
- 모든 compiler/tool version 및 OS 조합: 전수 검증 아님.

미실행 상태를 실제 제품 PASS로 확대 해석하지 않는다.
