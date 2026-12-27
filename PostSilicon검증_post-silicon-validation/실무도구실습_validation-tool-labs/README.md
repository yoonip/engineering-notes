# Post-Silicon Validation 실무 도구 실습실 | Tool Labs and Recipes

## Toolchain Workbench — 실제 빌드·링커·동시성·커버리지 실습

[컴파일러·링커·실행 검증 도구 실습실](master-lab/toolchain-workbench/README.md) — GCC/Clang, CMake/Ninja/Make/CTest, gcov/LLVM coverage, C11 atomic FIFO, 5개 CPU/ISA 대상 교차 빌드, synthetic Cortex-M7 ELF와 linker ASSERT, 바이너리 검사, 79단계 실제 실행 및 결과 파일 235개 해시 검증. 실제 CPU 실행 및 실물 보드 시험과 구분합니다.

## 종합 실무 검증 실습 (Master Lab)

[Post-Silicon Validation Master Lab](master-lab/README.md) — 9개 심화 장, 110개 추가 전문 도구·시험 항목, 보드별 시험 설계, 실행 가능한 C/Python 모델, CSV 분석, 한 번에 실행하는 배치 및 실제 호스트 검증 기록. 실물 시험과 호스트 모델을 구분합니다.

[기존 197개 도구 총정리](../검증도구와실행환경_validation-toolchain.md)에서 이어지는 실무 심화 과정. 도구가 해결하는 문제, 사용할 명령, 관찰할 결과, 실패의 원인 후보, 증거의 범위까지 다룬다. 제품/칩/조직별 내부 도구는 공개 자료로 확정할 수 없다.

## 읽는 순서

| 문서 | 무엇을 배우는가 |
| --- | --- |
| [01. C·ELF·JTAG·부팅](01-build-debug-boot.md) | GCC/Clang으로 컴파일, 기계어와 링커 맵, GDB/OpenOCD, STM32/Zynq 부팅 문제 진단 |
| [02. Linux·PCIe·DMA·메모리·RTL](02-kernel-pcie-dma.md) | 열거, BAR, IRQ, 주소 변환, cache coherency, 데이터 비교, 시간 초과, ILA 파형, RAS |
| [03. SerDes·계측·전력·PVT·시스템](03-electrical-system.md) | PRBS/BER, eye/jitter, 전력·온도·shmoo, GPU/NPU, 장시간 및 제조 연계 |
| [04. 추가 실무 도구 및 자동화](04-additional-tools-automation.md) | 기존 목록을 보강하는 도구, 직무별 사용법, 배포/실험실 운영/실패 보고 |
| [검증 코드 및 결과](#실행해-보기) | 호스트에서 실제 컴파일하고 실행하는 C/Python 소스 |

## 실행해 보기

Ubuntu 계열 Linux의 예: sudo apt install build-essential clang python3 git. GCC/Clang/Python 경로가 잡혀 있어야 한다. Windows에서는 WSL 또는 Linux SSH 호스트에서 실행할 수 있다.

```bash
git clone --depth 1 https://github.com/yoonip/engineering-notes.git
cd engineering-notes/PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs
python3 -m unittest -v
python3 lab.py suite run-001
python3 lab.py ber 3750000000000
# run-001은 신규 경로이어야 한다. 다시 실행할 때 run-002 등 새 이름을 쓴다.
```

- [dma_oracle.c](dma_oracle.c): 임의 데이터 길이에 대해 인덱스 기반 참조 패턴을 생성하고 memcpy 모의 전송의 결과를 검사한다. 선택한 위치에 1비트 오류를 주입할 수 있다. 실제 DMA 장치를 접근하지 않는다.
- [lab.py](lab.py): GCC/Clang 빌드 및 38개 실행 사례, 종료 코드/경과 시간/출력 판정, artifact SHA256, PCI sysfs 읽기 전용 관측, 무오류 BER 상한 계산.
- [test_lab.py](test_lab.py): Python 표준 unittest로 잘못된 입력, 정해진 종료 코드, timeout, 도구 미설치, sysfs 모의 경로를 검사한다. 외부 Python 패키지 불필요.

```bash
gcc -std=c11 -O2 -Wall -Wextra -Werror dma_oracle.c -o oracle
./oracle 4096
./oracle 4096 4095
# 두 번째 실행은 의도적인 FAIL이며 종료 코드 1이 정상적인 오류 검출 증거다.
```

정상 예: PASS bytes=4096 mismatches=0. 오류 주입 예: FAIL bytes=4096 mismatches=1 first=4095 expected=92 actual=93. 물리 장치 결과와 혼동하지 않는다. oracle은 데이터 비교 방법을 검증할 뿐, 메모리 장치 자체의 fault coverage를 보장하지 않는다.

선택 실습: Linux에서 lspci -nn으로 본인이 관리하는 장치의 BDF를 확인한 다음 `python3 lab.py pci 0000:01:00.0`의 예시 주소를 실제 주소로 교체한다. 이 기능은 문서화된 sysfs 속성만 읽고 config/resourceN, /dev/mem, reset, unbind, flash, register 쓰기를 하지 않는다. OBSERVED는 관측이지 PASS가 아니다. 권한 부족이나 누락 속성도 명시한다. 실제 장치에서 이 기능을 실행하지 않았다.

## 실제 수행한 검증 기록

작성 환경: x86-64 Linux 컨테이너, GCC 14.2.0, Clang 17.0.0, Python 3.13.5. 2026-12-25.

| 시험 | 실측 결과 |
| --- | --- |
| 두 컴파일러별 빌드 및 버전 조회 | 4/4 PASS |
| 정상 길이 1, 63, 64, 65, 4095, 4096, 4097, 1048576 | 16/16 PASS |
| 각 컴파일러 4개의 오류 주입 | 8/8 PASS (오류가 올바르게 검출됨) |
| 각 컴파일러 5개의 잘못된 입력 | 10/10 PASS |
| Python unittest | 4/4 PASS |
| 생성된 host artifact SHA256 재계산 | 4/4 일치 |
| 3.75e12 bit, 0 error, 단측 95% | 7.988619396140783e-13 (계산 예시) |
| 실제 PCIe DMA/STM32/ILA/IBERT/계측기/ATE | NOT_RUN — 이 작성 환경에 연결하지 않음 |

업로드된 세 소스의 Git blob SHA가 실제 테스트한 파일과 일치한다. Git blob SHA는 Git 객체 식별자이며 아래 SHA256 파일 해시와 다른 값이다.

| 소스 | SHA256 |
| --- | --- |
| dma_oracle.c | c42a8e630d30ff042a589320059883074c9f0e8235bb1ff4f92d20e3b20823bc |
| lab.py | 62fc01e634550dd0624a19bb005a9d6fd74760839c45b7390c5d92efee25f9b9 |
| test_lab.py | 08a27400b67e722115efdf91c6babe9f27256eac685d15f0c80d1db52e8c1958 |

실습 결과는 report.json에서 확인하고 sha256.json의 각 해시를 재계산한다. suite의 PASS는 예상 종료 코드와 오류 주입 위치 검증 범위에 한정된다. 실제 시험에서는 stdout의 결과 schema와 데이터 전체, 독립 reference, timeout 시 partial logs, 프로세스/장비 cleanup, hardware lock을 별도로 보강해야 한다. 이 샘플의 timeout은 직접 실행한 자식 프로세스를 대상으로 한다. 장비 제어나 프로세스 트리 종료를 위한 범용 runner가 아니다.

## 상태와 안전

HOST_MOCK / MODEL / FPGA_HW / SILICON_HW를 분리한다. 상태 변경(reset, flash, clock, voltage, kernel module, driver unbind, raw block writes, error injection)은 전용 장비·문서·복구 계획·승인이 있는 경우만 수행한다. 실제 장비 명령은 구성에 따라 달라지며 본 문서의 예제는 자동 실행 스크립트가 아니다. 공개 GitHub에 장비 일련번호, 사내 주소, dump의 비밀정보, 고객 로그, 독점 firmware를 올리지 않는다.
