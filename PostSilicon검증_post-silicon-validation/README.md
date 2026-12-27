# Post-Silicon 검증 기초와 실무 | Post-Silicon Validation Foundations and Practice

## Toolchain Workbench — 실제 빌드·링커·동시성·커버리지 실습

[컴파일러·링커·실행 검증 도구 실습실](실무도구실습_validation-tool-labs/master-lab/toolchain-workbench/README.md) — GCC/Clang, CMake/Ninja/Make/CTest, gcov/LLVM coverage, C11 atomic FIFO, 5개 CPU/ISA 대상 교차 빌드, synthetic Cortex-M7 ELF와 linker ASSERT, 바이너리 검사, 79단계 실제 실행 및 결과 파일 235개 해시 검증. 실제 CPU 실행 및 실물 보드 시험과 구분합니다.

## 종합 실무 검증 실습 (Master Lab)

[Post-Silicon Validation Master Lab](실무도구실습_validation-tool-labs/master-lab/README.md) — 9개 심화 장, 110개 추가 전문 도구·시험 항목, 보드별 시험 설계, 실행 가능한 C/Python 모델, CSV 분석, 한 번에 실행하는 배치 및 실제 호스트 검증 기록. 실물 시험과 호스트 모델을 구분합니다.

컴퓨터는 입력을 받아 저장한 프로그램의 명령을 실행하고, 메모리나 입출력 장치에 결과를 남기는 시스템입니다. 이 학습 과정은 비트와 논리 회로에서 출발해 CPU·메모리·운영체제가 프로그램을 실행하는 원리를 설명하고, 제작된 칩이 사양대로 동작하는지 확인하는 실무로 이어집니다.

Post-Silicon Validation에서는 출시 전에 칩과 보드의 기능, 호환성, 성능, 전력과 동작 여유를 시험합니다. 같은 실패도 회로, 펌웨어, 커널, 시험 프로그램, 계측 조건 중 어디에서 시작했는지에 따라 재현과 해결이 달라집니다. [검증 계획과 실패 분석](기초와실무_core/08-시험설계와실패분석_test-design-and-debug.md) · [특성 평가와 양산 검증](기초와실무_core/09-PVT와제품검증_characterization-and-qualification.md)

```mermaid
flowchart LR
  B["비트·게이트·클록"] --> C["CPU·메모리·입출력"]
  C --> O["펌웨어·운영체제·프로그램"]
  C --> D["RTL·칩과 보드"]
  O --> T["실리콘 시험·실패 분석"]
  D --> T
  T --> M["기능·성능·전력·신뢰성 증거"]
```

## 컴퓨터는 어떻게 동작하나요

| 글 | 읽고 나서 설명할 수 있는 것 |
| --- | --- |
| [01 컴퓨터의 구성과 프로그램](기초와실무_core/01-컴퓨터의구성과프로그램_computer-fundamentals.md) | 비트가 수와 명령을 나타내는 법, 논리 회로와 클록, CPU·메모리·저장장치, 저장 프로그램 |
| [02 명령어와 프로세서](기초와실무_core/02-명령어와프로세서_cpu-architecture.md) | x86-64·Arm·RISC-V, ISA와 구현, 파이프라인, 분기·예외, SIMD와 멀티코어 |
| [03 메모리 계층과 주소](기초와실무_core/03-메모리계층과주소_memory-systems.md) | SRAM·DRAM·DDR, 캐시, 가상·물리·DMA 주소, TLB·MMU·IOMMU, NUMA·ECC |
| [04 운영체제와 펌웨어](기초와실무_core/04-운영체제와펌웨어_os-and-firmware.md) | PC·서버·임베디드의 부팅, UEFI·ACPI·Devicetree, 시스템 호출과 스케줄링, 커널 드라이버 |
| [13 시스템 C와 바이너리 읽기](기초와실무_core/13-시스템C와바이너리_systems-c-and-binaries.md) | 포인터와 정수 폭, 엔디언, ELF, 교차 컴파일 확인, 비트 연산과 장치 접근 |

## 칩과 주변 장치는 어떻게 연결되나요

| 글 | 읽고 나서 설명할 수 있는 것 |
| --- | --- |
| [05 SoC와 인터페이스](기초와실무_core/05-SoC와인터페이스_soc-and-interfaces.md) | 온칩의 AMBA·AXI·NoC, MMIO·DMA, PCIe·CXL·USB·NVMe·이더넷과 저속 주변 장치 버스 |
| [06 디지털 회로와 칩 설계](기초와실무_core/06-디지털회로와칩설계_digital-and-chip-design.md) | 게이트·플립플롭·상태기계, RTL에서 칩까지, setup·hold, CDC·RDC, DFT |
| [10 병렬 컴퓨팅과 가속기](기초와실무_core/10-병렬컴퓨팅과가속기_parallel-and-accelerators.md) | CPU 병렬화·GPU·NPU·DSP, 큐와 데이터 이동, 수치 비교와 성능 상한 |
| [14 전력·클록·열과 절전 상태](기초와실무_core/14-전력클록과열관리_power-clocks-thermals.md) | 전력과 에너지, 전원과 클록의 제어, DVFS·절전·복귀, 전압 강하와 온도 제한 |

## 제작한 칩은 어떻게 검증하나요

| 글 | 읽고 나서 할 수 있는 일 |
| --- | --- |
| [07 첫 실리콘과 계측](기초와실무_core/07-첫실리콘과계측_first-silicon-and-instrumentation.md) | 전원·클록·리셋부터 첫 로그까지 확인하고, 오실로스코프·프로토콜 분석기·JTAG의 관측 범위를 구분합니다. |
| [08 시험 설계와 실패 분석](기초와실무_core/08-시험설계와실패분석_test-design-and-debug.md) | 사양을 시험으로 바꾸고 기대값·경계 조건·첫 실패 기록을 준비합니다. |
| [09 PVT와 제품 검증](기초와실무_core/09-PVT와제품검증_characterization-and-qualification.md) | 전압·온도·개체 변화, 슈무 플롯, 통계와 측정 오차를 읽고 특성 평가·양산 시험·신뢰성 평가를 구분합니다. |
| [11 검증 자동화와 측정 데이터](기초와실무_core/11-검증자동화와측정데이터_validation-automation.md) | 실험을 다시 실행할 수 있게 기록하고 미제출·시간 초과·지연·데이터 불일치를 나누어 판정합니다. |
| [12 제품별 검증 경로와 종합 연습](기초와실무_core/12-제품별검증경로와종합연습_product-tracks-and-capstone.md) | PC·서버·임베디드·가속기·메모리·스토리지·차량 제어기에서 필요한 시험과 증거를 고릅니다. |

## 제품에 따라 더 깊게 공부할 주제

| 글 | 읽고 나서 설명할 수 있는 것 |
| --- | --- |
| [15 가상화와 부팅 신뢰](기초와실무_core/15-가상화와부팅신뢰_virtualization-and-boot-trust.md) | 게스트의 가상 장치·IOMMU·SR-IOV, 이미지 검증과 측정 부팅 |
| [16 저장장치와 파일시스템](기초와실무_core/16-저장장치와파일시스템_storage-and-persistence.md) | OS 쓰기에서 NVMe 완료까지, 파일의 지속성과 중단 복구 시험 |
| [17 실시간 시스템과 복구](기초와실무_core/17-실시간시스템과복구_realtime-and-recovery.md) | 인터럽트에서 마감까지, 우선순위 역전, 워치독과 실제 진행 조건 |

## 처음 공부할 때

1. 01~04장을 읽고 C 프로그램의 덧셈과 파일 읽기가 CPU·메모리·커널을 어떻게 거치는지 각각 그려 보세요. 13장의 C 예제를 실행하면 소스, 기계어, 레지스터 비트를 연결할 수 있습니다.
2. 05~07장에서 I/O 요청 하나와 부팅 단계 하나를 골라, 하드웨어에서 어떤 신호를 보고 소프트웨어에서 어떤 기록을 볼지 적습니다.
3. 08~09장과 11~12장에서 정상·경계·오류 입력을 설계하고, 통과와 실패를 가를 기준을 한 줄로 써 봅니다. 10장과 14장은 성능이 낮아지는 이유를 데이터 이동, 전력과 온도에 연결할 때 참고합니다.

## 핵심 개념 420 — 독립 개념 학습

[Post-Silicon Validation 핵심 개념 420](핵심개념_core-concepts/README.md) — Bootloader, ARM, Linux, MMIO, DMA, PCIe, AXI, DDR, SerDes, 전력·클록·PVT, 오류 분석, 양산 시험 및 검증 방법론 등 420개 주제를 각기 독립적인 개념 문서로 정리합니다. 세 번째 심화에서는 디지털 회로·CDC, AXI/CHI/PCIe transaction, NVMe·UFS·주변장치 및 산업 통신, Cortex-M·RTOS·Linux 내부 구조, RISC-V·디버깅 및 검증 의사결정 60개를 추가했습니다. 기존 240개 문서를 유지하고 메모리·IOMMU, 고속 링크·계측, DDR·CPU, 성능·검증 설계, ASIC·제조, Linux·펌웨어, 신뢰성·현장 실패 및 고급 인터커넥트·AI 가속기 심화 120개를 추가했습니다. 기존 기초 68개를 유지하고 CPU·ARM, 부팅·Linux, DMA·DDR·AXI, PCIe·SerDes, 계측·PVT·신뢰성, 검증·양산, AI 가속기, 시스템 C, 주변장치·보안·안전 심화 172개를 추가했습니다. 문서별 원리·구조·세 가지 가상 예시·실무 관점·질문과 답을 제공하며, 실제 보드 실습과 결과 기록은 아래 실행형 자료와 구분합니다.

## 실행형 실습

[실행형 Post-Silicon Validation 실습](실행형실습_executable-labs/README.md)에서 60개 분야의 검증 계획, C/Python 코드, ARM 교차 빌드, Linux 커널 모듈, 실행 스크립트와 실제 검증 결과를 확인할 수 있습니다. 각 항목에서 호스트 모델·컴파일·실물 시험을 구분합니다.

## 심화 검증

[Post-Silicon 심화 검증](심화검증_advanced/README.md)에서 CPU·DDR·PCIe와 장치 오류, 저전력 복귀와 계측, 부하 시험, 가상 플랫폼과 실장비의 결과를 대조하는 방법을 더 자세히 살펴봅니다.

## 펌웨어·하드웨어·검증 업무

| 실무 경로 | 연결하는 작업 |
| --- | --- |
| [펌웨어 실무](펌웨어실무_firmware-practice/README.md) | 시작 코드와 링커 맵, 레지스터·IRQ, RTOS, 업데이트와 호스트 드라이버 |
| [하드웨어 실무](하드웨어실무_hardware-practice/README.md) | 회로도와 BOM, 보드 첫 전원, 레벨·ADC, 기판 제조 검사와 FPGA |
| [검증 업무](검증업무_validation-workflow/README.md) | 요구서와 시험 설계, 치구, 최초 실패 분석과 팀 간 인계, 회귀와 부팅 장애 교차 진단 |

## 실무 도구와 실행 환경

[Post-Silicon Validation 실무 도구 총정리](검증도구와실행환경_validation-toolchain.md) — 컴파일러·링커, OpenOCD/GDB, 부트로더, Linux, PCIe/DMA, DDR, ILA/IBERT, SerDes·계측, GPU/NPU, 자동화, ATE/SLT까지 16개 분야 197개 도구 및 도구군의 역할과 증거, 실행 예제, 보드별 검증 범위를 정리합니다.

[실무 도구 심화 실습실](실무도구실습_validation-tool-labs/README.md) — 추가 76개 도구·세부 기능, C/Python 실행 코드, 컴파일·JTAG·부팅·PCIe/DMA·SerDes·PVT·자동화 실습서와 호스트 테스트 기록.

## 장비 실습과 더 읽을 자료

[AX7015B와 Ubuntu 보드 실습](AX7015B실습_zynq-lab.md)은 공통 개념을 특정 장비에 적용한 예입니다. 실제 장비가 없어도 위 과정의 비트 연산과 판정 예제, 가상 측정표를 따라갈 수 있습니다.

[전자·컴퓨터공학](../전자컴퓨터공학_ece/README.md) · [공학 기초](../공학기초_foundations/README.md) · [반도체 설계](../반도체설계_semiconductor-design/README.md) · [현장 계측과 검증](../현장계측과검증_measurement-validation/README.md) · [설계와 검증 사례](../설계와검증사례_engineering-cases/README.md)

## English summary

Start with bits, logic, CPUs, memory, and operating systems, then move through interfaces, chip design, lab measurements, characterization, and failure analysis. The practical tracks cover firmware development, board bring-up, and validation workflow. AX7015B and Ubuntu provide a worked example alongside tracks for client, server, embedded, accelerator, and other products.
