# Post-Silicon Validation Master Lab | 실무 검증 도구 종합 실습

## Toolchain Workbench — 실제 빌드·링커·동시성·커버리지 실습

[컴파일러·링커·실행 검증 도구 실습실](toolchain-workbench/README.md) — GCC/Clang, CMake/Ninja/Make/CTest, gcov/LLVM coverage, C11 atomic FIFO, 5개 CPU/ISA 대상 교차 빌드, synthetic Cortex-M7 ELF와 linker ASSERT, 바이너리 검사, 79단계 실제 실행 및 결과 파일 235개 해시 검증. 실제 CPU 실행 및 실물 보드 시험과 구분합니다.

[기존 실습실](../README.md) · [197개 도구 카탈로그](../../검증도구와실행환경_validation-toolchain.md) · [추가 76개 도구](../04-additional-tools-automation.md)

기존 카탈로그에서 한 단계 더 나아가 **무엇을 검증할지 정하고, 코드를 작성하고, 실제 증거를 수집하고, 실패를 분류하고, 다음 엔지니어가 재현할 수 있도록 기록하는** 흐름을 한 번에 학습한다. 특정 기업의 내부 도구나 실제 제품의 합격 기준을 추정하지 않는다.

## 실무 교육 과정

| 장 | 내용 | 확보할 수 있는 증거 |
| --- | --- | --- |
| [01. 환경 구성과 실행 원리](01-environment-toolchain.md) | Linux/Windows, GCC/Clang, linker, ELF, GDB/OpenOCD, cross toolchain, QEMU, Git | 버전, 바이너리, 심볼, 빌드 |
| [02. 레지스터·DMA·펌웨어 C](02-register-dma-c.md) | endian, W1C, timeout, alignment, ring, CRC, cache, IRQ, error recovery | 정상/오류 주입, 경계 검사 |
| [03. SoC·Linux·인터페이스](03-soc-linux-interfaces.md) | boot, Device Tree, Linux kernel, PCIe/CXL, DDR, USB, Ethernet, CAN, storage, compliance | 상태, 로그, trace, protocol |
| [04. 물리 계측·SerDes·전력·PVT](04-electrical-characterization.md) | IBERT/ILA, BER/eye, VNA, scope, SCPI, power, clock, reset, shmoo, ATE/SLT | 파형/통계/측정 조건 |
| [05. GPU/NPU·RAS·신뢰성·시스템](05-accelerator-reliability.md) | reference, queue, power/performance, errors, reboot, manufacturing correlation | 정확성, 성능, 회복 |
| [06. 자동화·증거·버그 리포트](06-validation-operations.md) | HIL, lab lock, first failure, test matrix, reproducibility, bug report, CI, review | JSON/CSV, hash, verdict |
| [07. 전문 도구·공개 시험 스위트](07-specialized-toolkit.md) | 실제 업무별 확장 도구, 아키텍처/프로토콜/펌웨어/계측/신뢰성 | 도구별 실제 적용 범위 |
| [08. 보드별 실습 설계·면접 연결](08-board-plans.md) | STM32F767ZI, AX7015B, Nexys4 DDR, Pi4, ESP32와 호스트 | 실제 수행 여부 및 한계 |
| [09. 실행 검증 기록](09-verified-results.md) | C/Python/CSV 원본과 실행 범위 | 실제 host 결과, 해시 |

## 심화 실습: Field Diagnostics Lab

[현장 실패 분석 실습실](field-diagnostics/README.md) — PCIe config/TLP, 부팅 checkpoint, register snapshot, DMA 거래·binary 비교, 시험계획 coverage 및 실제 GCC/Clang/Python 호스트 검증 기록. 기존 Master Lab과 독립 실행하며 실물 장비를 자동 제어하지 않는다.

## 바로 실행: 호스트 모델 전체

필요한 환경은 GCC, Clang, Python 3이다. 새 Ubuntu 환경에서는 패키지 관리자의 설치 안내를 먼저 확인한다. 예: sudo apt install build-essential clang python3 git. 설치를 스크립트에 숨기지 않았다.

~~~bash
git clone --depth 1 https://github.com/yoonip/engineering-notes.git
cd engineering-notes/PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs/master-lab
python3 run_all.py master-run-001
python3 evidence.py latency examples/latency.csv
python3 evidence.py power examples/power.csv
python3 evidence.py axi examples/axi.csv
python3 evidence.py shmoo examples/shmoo.csv
~~~

run_all.py는 새 출력 폴더를 생성한다. 기존 폴더에 덮어쓰지 않는다. GCC/Clang을 각각 O0/O2/O3으로 빌드 및 실행하고 Clang ASan/UBSan과 Python 단위 테스트를 추가 실행한다. 컴파일 로그, stdout/stderr, report.json 및 sha256.json을 만든다. 사용자 보드/장치에 연결하지 않는다. 설치·다운로드·플래시·전원 제어·자동 재시도는 하지 않는다. 외부 라이선스 없이 호스트 실습을 먼저 수행할 수 있다.

| 파일 | 목적 |
| --- | --- |
| [host_models.c](host_models.c) | W1C 모델, endian, bounded polling, ring wrap, CRC32, guard byte 및 boundary test |
| [evidence.py](evidence.py) | 지연 분포, 전력 적분, AXI W channel capture 검사, shmoo, counter delta, BER |
| [test_evidence.py](test_evidence.py) | 정상·실패·잘못된 입력·누락된 샘플의 단위 테스트 |
| [run_all.py](run_all.py) | 한 번에 실행하는 호스트 검증, 결과 보존 및 SHA256 |
| [예제 AXI](examples/axi.csv) · [지연](examples/latency.csv) · [전력](examples/power.csv) · [shmoo](examples/shmoo.csv) | 합성 데이터. 실제 장비 결과가 아님 |

분석 CLI의 성공 종료는 파일 분석에 성공했다는 뜻이다. 예제 AXI 파일은 의도적으로 한 cycle의 규약 위반이 있고 shmoo에 FAIL/INCOMPLETE가 있다. 분석 결과를 별도로 판정한다. 자동 판정기의 출력과 실제 실리콘 결과를 혼동하지 않는다.

## 실행 수준과 안전

- HOST_MODEL: 호스트 C/Python 모델·판정기. 실제 SoC 동작을 증명하지 않는다.
- SIM/MODEL: RTL, QEMU, Renode 또는 vendor model. 모델에서 표현한 범위만 검증한다.
- FPGA_HW: 실제 구현된 FPGA bitstream과 보드. 제품 ASIC의 PVT/DFT와 다르다.
- SILICON_HW: 승인된 실제 타깃 실리콘의 지정 revision 및 측정 조건.
- BLOCKED/NOT_RUN: 장비·권한·구성·라이선스가 없거나 아직 실행하지 않음.
- 실제 하드웨어 절차의 명령은 예시다. reset/flash/MMIO 쓰기, driver 변경, 전압·주파수 sweep, raw storage write, fault injection은 제품별 사양과 승인된 복구 계획을 확보한 뒤 별도 수행한다.

2026-12-26 실행 검증과 소스 해시는 [검증 기록](09-verified-results.md)을 참고한다. 타깃 보드, 상용 EDA/계측기, 실제 ATE는 이번 실행 환경에 연결되지 않았다.
