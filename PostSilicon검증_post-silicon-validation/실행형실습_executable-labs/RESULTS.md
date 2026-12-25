# 검증 기록 | 2026-12-25

실행 환경: x86_64 Linux sandbox, GCC 14.2.0 (Debian 14.2.0-19), Clang 17.0.0, Python 3.13.5, Linux kernel headers 6.12.107+deb13-amd64.

## 실제 실행

- C 일반 빌드 GCC, Clang: -std=c11 -Wall -Wextra -Werror -pedantic -O2 -pthread. 각각 12개 PASS.
- C ASan/UBSan 빌드 GCC, Clang: -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer. 각각 12개 PASS.
- Python: 11 unittest methods, OK.
- ARM: armv7a-none-eabi/cortex-a9 ELF32 ARM; aarch64-none-elf/cortex-a72 ELF64 AArch64; armv7em-none-eabi/cortex-m7 ELF32 ARM. 각 compile PASS; readelf header 및 symbol 검사 수행.
- 커널 모듈: make -C /usr/src/linux-headers-6.12.107+deb13-amd64 M=<lab>/kernel W=1 modules. validation_counter.ko ELF64 x86-64 생성 확인. 초기 코드의 no_llseek가 해당 헤더에서 정의되지 않아 빌드 실패했으며 seq_file(single_open/seq_read/seq_lseek/single_release) 인터페이스로 수정 후 빌드 PASS. 모듈은 로드하지 않음.
- run_host.sh 통합 실행 종료 코드 0. 자동 retry 없음.

C 12개 그룹:
```text
PASS mmio
PASS pci_config
PASS address_translation
PASS dma_cache
PASS axi
PASS interrupt_model
PASS ordering
PASS memory_patterns
PASS integrity
PASS timeout_wrap
PASS accelerator
PASS elf
```

Python 11개 테스트:
```text
test_ber ... ok
test_correlation ... ok
test_energy ... ok
test_fifo ... ok
test_parity ... ok
test_pci_inventory ... ok
test_reset ... ok
test_result ... ok
test_sequence ... ok
test_shmoo ... ok
test_timing ... ok
Ran 11 tests
OK
```

## 검증된 소스의 Git blob SHA-1

| 파일 | SHA-1 |
| --- | --- |
| core_lab.c | 2d8dc7f84b9275e025b77fbe6a6c5fd283c07dde |
| validation_lab.py | 8b7050081f62b4fcfd8fbc86d51c9a4ad42b4eb6 |
| arm_registers.c | 61777885e081f37a26b52c730092ed6fc3d496b7 |
| kernel/validation_counter.c | 15071fba325b5e1847eb213cd6c73efad32aa7d7 |
| kernel/Makefile | b931a11ca37907b3e68fd8e748e3516deec3bbed |
| run_host.sh | 31b5b3d865f73812c45a509a83d0f47f0692119f |

로컬 git hash-object와 GitHub blob 생성 결과가 일치했습니다. Git blob hash는 소스 동일성 확인용이며 보안 서명의 대체물이 아닙니다.

## 제한 및 미실행

실물 보드 연결, ARM 실행, kernel module load, QEMU 부팅, RTL simulator, formal, 실제 SerDes/DDR/PCIe/DMA, SI/PI/PVT 계측, ATE/SLT/OSAT, GPU/NPU 실기 및 GitHub Actions는 이번 실행에 포함되지 않았습니다. 기초 모델의 PASS를 물리 시험 PASS로 확대 해석하지 않습니다.
