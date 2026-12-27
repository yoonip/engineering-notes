# Toolchain Workbench | 컴파일러·링커·실행 검증 도구 실습실

[Master Lab](../README.md) · [Field Diagnostics](../field-diagnostics/README.md)

Post-Silicon Validation 업무에서 필수인 컴파일러, 빌드 시스템, 바이너리 분석, 소프트웨어 검사기 검증을 실제 도구로 실행한다. GCC/Clang, Make/Ninja, CMake/CTest, gcov/LLVM coverage, LLD, readelf/objdump/nm/size/addr2line을 연결하는 실습이다.

| 과정 | 실무에서 해결하는 문제 |
| --- | --- |
| [01. 개발 환경과 빌드 시스템](01-build-toolchain.md) | 설치 확인, compiler/generator 구분, CMake, Make, Ninja, CTest, 실패 원인 |
| [02. C11 동시성과 테스트](02-concurrency-coverage.md) | 실제 두 스레드의 FIFO, acquire/release, 오류 판정, sanitizer, coverage |
| [03. 교차 컴파일·ELF·링커](03-cross-elf-linker.md) | M7/A9/A53/RV32/RV64 object, startup, vector, section, VMA/LMA, linker ASSERT |
| [04. 바이너리 분석과 디버그 인계](04-debug-and-regression.md) | symbols, disassembly, source location, GDB/OpenOCD 적용 조건, regression evidence |
| [05. 실제 실행 결과](05-verified-results.md) | 79단계, CTest 9건, cross object 5개, synthetic ELF, 235개 artifact hash |

## 한 번에 실행

Linux 또는 WSL의 Linux 사용자 공간에서 실행한다. GCC/Clang/CMake/CTest/Make/Ninja/binutils/LLVM/LLD/Python/Git이 필요하다. 설치와 PATH 조정은 01장을 참고한다.

~~~bash
git clone --depth 1 https://github.com/yoonip/engineering-notes.git
cd engineering-notes/PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs/master-lab/toolchain-workbench
python3 run_workbench.py run-001
~~~

출력 디렉토리는 새 경로여야 한다. 필요한 도구가 없으면 BLOCKED, 실행 실패가 발생하면 최초 실패에서 중단한다. 스크립트가 패키지를 설치하거나 보드를 조작하지 않는다.

| 소스 | 역할 |
| --- | --- |
| [CMakeLists.txt](CMakeLists.txt) | C11 host executable, compiler warnings, CTest, instrumentation |
| [queue_test.c](queue_test.c) | single-producer/single-consumer FIFO와 실제 pthread 전달·판정 |
| [core_probe.c](core_probe.c) | 다섯 CPU/ISA 설정으로 freestanding object 생성 |
| [startup_m7.c](startup_m7.c) · [vectors_m7.S](vectors_m7.S) | 교육용 초기화 코드와 예외 벡터 |
| [synthetic_m7.ld](synthetic_m7.ld) | 가상 주소 공간과 linker assertion |
| [run_workbench.py](run_workbench.py) | 도구 실행, JUnit/ELF/coverage 확인, 로그와 checksum |

~~~mermaid
flowchart LR
  C["Host C / pthread"] --> G["GCC / Clang"]
  G --> B["CMake + Ninja / Make"]
  B --> T["CTest + JUnit"]
  T --> V["gcov / llvm-cov / ASan / UBSan"]
  F["Freestanding C + ASM + linker script"] --> X["Clang cross target + LLD"]
  X --> E["ELF / map / vector"]
  E --> D["readelf / llvm-objdump / contract"]
  V --> R["Report + raw evidence + SHA256"]
  D --> R
~~~

## 범위

실제로 실행한 것은 x86-64 host C 테스트, 분석 도구 및 교차 빌드이다. ARM/RISC-V 산출물은 대상 CPU에서 실행하지 않았고 가상 Cortex-M7 ELF의 주소는 실제 STM32/Zynq 보드 주소가 아니다. 이 이미지를 플래시하거나 실행하지 않는다. pthread와 C11 atomic의 결과는 device DMA/cache/MMIO ordering을 증명하지 않는다. GDB/OpenOCD, QEMU, 물리 계측은 NOT_RUN이다.
