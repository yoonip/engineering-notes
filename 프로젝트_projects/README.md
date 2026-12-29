# 구현 프로젝트

회로와 펌웨어, 정수 연산 모델과 학습 코드를 구현하고 실행 결과를 비교한 프로젝트를 모았습니다. 각 폴더에 소스와 실행 방법, 검증 조건을 함께 정리했습니다.

| 프로젝트 | 구현 내용 | 확인한 결과 |
| --- | --- | --- |
| [제조 trace 이상 탐지](st-awfd-anomaly-triage/README.md) | Strict-causal Transformer·CNN 비교, 저장 모델 추론, CSV·Excel 결과 저장 | CPU 모델·causal mask·결과 저장 회귀 9개 |
| [점자 → 한국어 Transformer](braille-transformer/README.md) | 문자 단위 encoder–decoder, 전처리·학습·생성 평가, CPU 앱 | 16 epoch 실험 기록, 합성 자료 회귀 6개 |
| [M2M100 · LoRA 영한 번역](en-ko-m2m100-lora/README.md) | 그룹 분할, LoRA 학습·평가, CPU·GPU 추론 앱 | 3 epoch 실험 기록, 합성 자료 회귀 6개 |
| [Transformer · DRAM-PIM](transformer-dram-pim/README.md) | 2-layer GPT RTL, Q8.8 기준 모델, K/V cache, E8M7 연산, DRAM 이벤트 분석 | Python 회귀·경계 검사, RTL 수치 비교, 저장된 Vivado 구현 결과 |
| [부분곱 제거 · CNN](cnn-partial-product-reproduction/README.md) | Signed 부분곱 열 제거, CMOS MAC netlist, CIFAR ResNet 양자화 | 산술 전수 비교 548,864건, 회귀 23개, 정수 출력 비교 |
| [MNIST 회로 추론](mnist-circuit-inference/README.md) | 학습 가중치의 저항 행렬 매핑, 2-layer 아날로그 추론 netlist | ngspice 두 표본 재실행, Python 기준 출력과 수치 비교 |
| [Embedded validation lab](embedded-validation-lab/README.md) | RV32I CPU, Arm·STM32·ESP32 펌웨어, UART 자동화 | RTL 14회, QEMU 실행, STM32 빌드, UART 검사 10개 |
| [STM32 · RPi4 실리콘 검증 벤치](stm32-linux-post-silicon-validation/README.md) | Cortex-M7 베어메탈·NVIC·DMA1, RPi4 커널 GPIO 드라이버, UART·MIPI-CSI 계측 | 실물 UART 200회·CSI 98프레임 기록, MMIO·벡터·DMA 오프라인 검산 8개 |
| [ATmega328P 전 블록(16/16) 검증 · 2D Shmoo · Digital Twin](uno-post-silicon-validation/README.md) | C11·어셈블리 91개 MMIO, 16개 전 실리콘 블록·Digital Twin, 워치독 PC 복원, Linux 6.x `serdev`·C++17 SLT | 실물 16단계·ADC 2,080회·3중 발진기·C++ SLT 1,000회(`100%`), 오프라인 검산·`pytest` 9개 |
| [28nm Artix-7 서브사이클 물리 검증 · DDR2 78ps Eye · ISO-26262 SEU](nexys4ddr-28nm-silicon-validation/README.md) | 12종 실리콘 프리미티브(`14.88 ps` MMCM·`1.51 ps` `CARRY4` TDC·`IDELAYE2` DDR2-400·`BSCANE2`·`ICAPE2`/TMR), 5칩 SLT, Linux 6.x `serdev`·Digital Twin | 실물 10단계·16레인 DDR2 Eye(`2,280 ps`, `91.2%` UI)·TMR SEU 90/90(`10 ns`)·C++ SLT 2,000회(`100%`), `pytest` 7개 |
| [FPGA validation harness](fpga-validation-harness/README.md) | FPGA 입력·출력 프레임, ADC 오류 시나리오, 검증 자동화 | RTL 64샘플, Python 오류·프레임 검사 |
| [AX7015B DMA 검증](ax7015b-post-silicon-validation/README.md) | 실제 ILA 데이터, RAM 제어, Linux 스택 경고 | 첫 왕복 256바이트 비교, 변조 검출과 빌드 기록 대조 |
| [XDMA의 4바이트 전송과 조기 종료](ax7015b-xdma-c2h-early-tlast/README.md) | PCIe 쓰기 요청의 주소와 데이터 경계에서 TLAST 추적 | 실물 수신값·동일 입력 재생·AMD 제보 원문과 첨부 자료 |
| [UART 수신 완료 중복 통지](ax7015b-uartps-duplicate-completion/README.md) | PS UART C 드라이버의 IRQ와 수신 요청 경계 추적 | 공식 예제 대조, 후속 12조건·46 IRQ, AMD 제보와 수정 후보의 한계 |
| [AXI 쓰기 대기 시간 검산](ax7015b-fpga-soc-lab/README.md) | 주소 대기와 데이터 수락이 겹치는 경우 | 수정판 정상 2,016조건과 실물 필터 16개 배치 |
| [AX7015B 부분 재구성](ax7015b-dfx-frame-accounting/README.md) | 연산 회로 교체 중 처리·폐기한 내부 프레임 | 실물 교체 4회와 오류 주입 5건, 저장 자료 반례 |
| [HDMI 화소 오류와 화면 정지](ax7015b-hdmi-loopback/README.md) | 외부 케이블로 되받은 영상의 진행과 무결성 | 720p 영상 4개 구간, 화소 반전과 태그 고정 검출 |
| [HDMI 영상 표본을 이더넷으로 읽기](ax7015b-hdmi-udp-frame/README.md) | 영상 수신과 패킷 응답을 한 회로에 통합 | 실물 응답 387건에서 표본 2,304개와 프레임 검사값 복원 |
| [HDMI 128장과 응답의 순서](ax7015b-hdmi-sequence/README.md) | 저장한 표본의 순번과 응답을 대조 | 4,481건에서 지연·반복과 미도착을 구별 |
| [영상 이중 버퍼와 전송 주기](ax7015b-live-buffers/README.md) | 수집과 전송이 겹치는 구간 측정 | 128장, 응답 3,457건과 반납 시점 127곳 |
| [영상 행렬곱의 마지막 항](ax7015b-image-matmul/README.md) | 입력 화소와 누적합, 양자화 결과 대조 | 내적 512개 중 마지막 항 누락을 8비트 출력이 가린 경우 172개 |
| [인과 디코더와 키·값 캐시](ax7015b-cached-decoder/README.md) | 일괄 처리와 순차 생성, 미래 기호 교체 | 합성 기호열 16개, 출력 점수 3,072개 대조 |
| [AXI 응답과 식별자](ax7015b-axi-interleave/README.md) | 여러 요청의 완료 순서를 ID별로 추적 | 실측 1,024행과 재독 96행 |
| [RISC-V 인터럽트와 복귀 주소](ax7015b-rv-interrupt/README.md) | 명령 완료, 예외 진입과 복귀 추적 | 실측 사건 206건 중 44건을 발췌해 복귀 4건 재검산 |
| [ML-KEM 키 생성의 계산 범위](ax7015b-polynomial-keygen/README.md) | 다항식 연산과 해시, 바이트 조립을 구분 | 공개 예제 25건의 실측 집계와 산술 예제 |
| [LiteX 부팅과 RAM 실행](ax7015b-litex-boot/README.md) | BIOS에서 복사한 프로그램으로 읽기 순서 확인 | 두 번의 부팅과 단어 1,024개씩 대조 |
| [ML-KEM-768의 묵시적 거절](ax7015b-kem-roundtrip/README.md) | 키 생성부터 재암호화와 대체값 선택까지 추적 | 공개 예제 167건 중 잘못된 암호문 27건의 대체값 확인 |
| [외부 메모리에서 읽은 언어 모델 가중치](ax7015b-ddr-inference/README.md) | Arm Linux와 8비트 병렬 내적 회로로 토큰 생성 | 토큰 64개와 행렬 2,752개의 입출력 지문 대조 |
| [신호 재개 후 718행만 들어온 영상](ax7015b-video-recovery/README.md) | 처음 두 행이 없는 프레임 식별과 채택 보류 | 실물 기록 27개 중 21개 채택, 세 차례 처리 재개 |
| [색상 표의 순서와 영상 검사합](ax7015b-palette-order/README.md) | 두 메모리 경로 구분과 클록 간 결과 전달 | 실물 720p 영상과 순서를 뒤집은 모의시험 대조 |
| [Practical Silicon Lab](practical-silicon-lab/README.md) | Arm64 시작 코드, JTAG TAP, Linux driver, 가상 bench | 오프라인·mock 검사 19개 |
| [신경망 에너지 모델](neural-network-energy-models/README.md) | 연산 정밀도·메모리 이동·에너지 수식의 수치 모델 | 단위 검사 8개와 수치 비교 108조건 |
| [Tiny Transformer RTL](tiny-transformer-rtl/README.md) | NumPy 학습과 Q8.8 가중치 export, SystemVerilog token 생성 | 네 입력 조건의 token·causal mask·EOS, RTL·JSON 가중치 일치 |

## 설계 선택과 새 실행 기록

[설계와 검증 사례](../설계와검증사례_engineering-cases/README.md)에서 C/C++·펌웨어·RTOS·인터럽트·DMA·SPI·I2C·CAN·UART·이더넷·워치독·리셋·USB·PCIe·펌웨어 업데이트·NVMe·eMMC·SD·저널 복구·NAND 관리·FTL 매핑·파일시스템 복구·백업 복원·RAID·I/O 재시도·ECC·DDR·RTL·CDC·칩 시험 자동화·AI·FPGA·SQLite의 요구사항과 대안, 재현 코드와 2026-10-21의 실행 결과를 읽으실 수 있습니다. [현장 계측과 검증](../현장계측과검증_measurement-validation/README.md)은 장비 사용·펌웨어 오류·칩 시험·자동화 절차를 관련 구현으로 연결합니다. 프로젝트별 이전 결과와 새 검사의 범위는 각 기록에서 구별합니다.

## 알고리즘과 개발 도구

| 프로젝트 | 내용 | 확인한 결과 |
| --- | --- | --- |
| [Coding practice toolkit](coding-practice-toolkit/README.md) | C·C++·Python 주석 예제, 입력 fixture, VS Code 실행·디버깅 도구 | 주석 코드 66개, fixture 실행 255회, 한글 경로 실행 |
| [기초 알고리즘 · 세 언어 비교](coding-practice-basics/README.md) | 센서 요약·빈도·정렬·BFS·DP·이분 탐색의 독립 실행 예제 | C/C++ 빌드 12개, Python 문법 검사 6개, 실행 18회 |
| [Python 연습문제 풀이](python-practice-solutions/README.md) | 공개 연습문제 39개의 풀이와 알고리즘별 학습 기록 | 로컬 테스트 65개, 함수 호출 4,190회 |
| [Python 기초 실습](python-foundations-practice/README.md) | 콘솔 예제와 독립 실행 HTML 50문항 | 허용 정답 68건 실행, 콘솔·화면 상태 전환 검사 |

## 코드와 검증

세부 실습은 아래 본문으로 바로 들어가실 수 있습니다.

- Practical Silicon Lab: [Arm64 시작과 UART](practical-silicon-lab/arm64/README.md), [JTAG TAP와 디버깅](practical-silicon-lab/jtag/README.md), [Linux 장치 I/O](practical-silicon-lab/linux/README.md), [검증 결과 판정](practical-silicon-lab/validation/README.md)
- Embedded validation lab: [MNIST의 학습·검증·추론](embedded-validation-lab/mnist/README.md)

RTL의 출력은 Python 정수 기준 모델과 대조하고, 펌웨어는 컴파일·시뮬레이션·통신 검사로 확인했습니다. 합성·배치배선 결과와 소프트웨어 시뮬레이션 결과는 해당 프로젝트의 검증 기록에서 구분합니다.

짧은 계산·언어 예제는 [examples](../예제_examples/README.md), Arm·RISC-V의 명령 단위 실행과 OpenOCD·GDB 실습은 [embedded-debug-labs](../예제_examples/임베디드디버깅_embedded-debug-labs/README.md)에 있습니다. [Programmers](../programmers/README.md)에는 문제 풀이와 학습 기록을 정리했습니다.

## English

These projects connect circuits, firmware, integer reference models and machine-learning experiments. Each directory contains the source, execution steps and verification conditions.

### Hardware, models and machine learning

| Project | Implementation | Recorded checks |
| --- | --- | --- |
| [Manufacturing-trace anomaly detection](st-awfd-anomaly-triage/README.md) | Strict-causal Transformer/CNN comparison, saved-model inference, CSV/Excel export | Nine CPU model, causal-mask and export regression checks |
| [Braille-to-Korean Transformer](braille-transformer/README.md) | Character-level encoder–decoder, preprocessing, training, generation evaluation and CPU app | Recorded 16-epoch experiment and six synthetic-data checks |
| [M2M100/LoRA English-to-Korean translation](en-ko-m2m100-lora/README.md) | Grouped data split, LoRA training/evaluation and CPU/GPU apps | Recorded three-epoch experiment and six synthetic-data checks |
| [Transformer/DRAM-PIM](transformer-dram-pim/README.md) | Two-layer GPT RTL, Q8.8 reference, K/V cache, E8M7 arithmetic and DRAM event analysis | Python regressions/boundaries, RTL numerical comparisons and recorded Vivado implementation |
| [Partial-product removal/CNN](cnn-partial-product-reproduction/README.md) | Signed partial-product removal, CMOS MAC netlists and quantized CIFAR ResNets | 548,864 exhaustive arithmetic cases, 23 regressions and integer-output comparisons |
| [MNIST circuit inference](mnist-circuit-inference/README.md) | Trained-weight resistor mapping and two-layer analog inference netlists | Two ngspice samples replayed against a Python reference |
| [Embedded validation lab](embedded-validation-lab/README.md) | RV32I CPU, Arm/STM32/ESP32 firmware and UART automation | Fourteen RTL runs, QEMU execution, STM32 build and ten UART tests |
| [STM32/RPi4 post-silicon testbench](stm32-linux-post-silicon-validation/README.md) | Cortex-M7 bare-metal/NVIC/DMA1 firmware, RPi4 kernel GPIO driver and UART/MIPI-CSI SLT | Recorded 200 UART cycles and 98 CSI frames, eight offline MMIO/vector/DMA checks |
| [ATmega328P full-die (16/16) validation, 2D Shmoo & Digital Twin](uno-post-silicon-validation/README.md) | Bare-metal C11/ASM (91 MMIOs), all 16 die blocks & Digital Twin, WDT PC recovery, Linux 6.x `serdev` driver and C++17 SLT | Recorded 16-stage silicon campaign, 2,080 ADC samples, 3-oscillator triangulation, 1,000 C++ SLT runs (`100%`) and nine `pytest` checks |
| [28nm Artix-7 sub-cycle physics, DDR2 78ps Eye & ISO-26262 SEU](nexys4ddr-28nm-silicon-validation/README.md) | Twelve 7-Series primitives (`14.88 ps` MMCM, `1.51 ps` `CARRY4` TDC, zero-MIG DDR2-400 `IDELAYE2`, `BSCANE2`, `ICAPE2`/TMR), 5-chip SLT, Linux 6.x `serdev` & Digital Twin | Recorded 10-stage silicon campaign, 16-lane DDR2 Eye (`2,280 ps`, `91.2%` UI), 90/90 `10 ns` TMR heals, 2,000 C++ SLT runs (`100%`) and seven `pytest` checks |
| [FPGA validation harness](fpga-validation-harness/README.md) | Input/output frames, ADC fault scenarios and automated validation | Sixty-four RTL samples and Python fault/frame checks |
| [AX7015B DMA validation](ax7015b-post-silicon-validation/README.md) | Captured ILA transfers, RAM and kernel stack diagnostics | 256-byte round trip and a one-bit negative control |
| [Early TLAST on a 4-byte XDMA write](ax7015b-xdma-c2h-early-tlast/README.md) | Trace the PCIe address and payload boundary on a 64-bit interface | Hardware captures, recorded-input replay and the AMD submission |
| [Repeated UART receive-completion notifications](ax7015b-uartps-duplicate-completion/README.en.md) | Trace PS UART C-driver IRQ and receive-request boundaries | Official-example controls, twelve later hardware conditions, AMD submission and candidate limits |
| [AXI write progress](ax7015b-fpga-soc-lab/README.md) | Concurrent address stalls and data acceptance | 2,016 valid simulation schedules and 16 hardware filter batches |
| [AX7015B partial reconfiguration](ax7015b-dfx-frame-accounting/README.md) | Frame accounting during module swaps | Four hardware swaps, five injected errors and offline counterexamples |
| [HDMI errors and frozen frames](ax7015b-hdmi-loopback/README.md) | Pixel integrity and frame progression over a physical loop | Four 720p windows with bit inversion and a frozen tag |
| [HDMI samples over Ethernet](ax7015b-hdmi-udp-frame/README.md) | Video capture and packet replies in one design | 2,304 pixels and frame checks from 387 hardware responses |
| [Frame order and response order](ax7015b-hdmi-sequence/README.md) | Reconstruct stored samples and distinguish gaps from late arrivals | 4,481 responses, including a repeated row |
| [Live double buffering](ax7015b-live-buffers/README.md) | Measure frame intervals and buffer release | 3,457 responses over 128 frames, 127 releases during capture |
| [The last term in an image dot product](ax7015b-image-matmul/README.md) | Compare captured inputs, full sums and quantized outputs | Quantization hid 172 of 512 simulated term omissions |
| [A cached causal decoder](ax7015b-cached-decoder/README.md) | Compare batch and incremental scores after changing future symbols | 16 synthetic sequences and 3,072 logits |
| [Interleaved AXI responses](ax7015b-axi-interleave/README.md) | Match transactions by ID across multiple outstanding requests | 1,024 trace rows and 96 repeated reads |
| [RISC-V interrupt returns](ax7015b-rv-interrupt/README.md) | Track instruction retirement and trap recovery | 44 selected events out of 206, four returns replayed |
| [ML-KEM key generation](ax7015b-polynomial-keygen/README.md) | Separate polynomial arithmetic, hashing and byte packing | Aggregates from 25 public cases and an arithmetic example |
| [LiteX boot and RAM execution](ax7015b-litex-boot/README.md) | Check access order after the BIOS copies an application | Two boots with 1,024 words each |
| [ML-KEM-768 implicit rejection](ax7015b-kem-roundtrip/README.md) | Trace key generation, re-encryption and fallback selection | 167 public cases including 27 fallback results |
| [Language model weights in external memory](ax7015b-ddr-inference/README.md) | Run Arm Linux with a parallel 8-bit dot product engine | 64 tokens and input and output fingerprints for 2,752 matrix calls |
| [A 718-line frame after signal resumption](ax7015b-video-recovery/README.md) | Detect two missing lines and hold the last valid result | 21 of 27 records accepted and three resumptions |
| [Palette order and frame checksums](ax7015b-palette-order/README.md) | Distinguish memory paths and transfer results across clock domains | 720p hardware observations and a simulated palette exchange |
| [Practical Silicon Lab](practical-silicon-lab/README.md) | Arm64 startup, JTAG TAP, Linux driver and virtual bench | Nineteen offline/mock checks |
| [Neural-network energy models](neural-network-energy-models/README.md) | Precision, data movement and analytical energy models | Eight unit tests and 108 numerical conditions |
| [Tiny Transformer RTL](tiny-transformer-rtl/README.md) | NumPy training, Q8.8 weight export and SystemVerilog token generation | Four input cases, causal masking, EOS and matching RTL/JSON weights |

### Algorithms and development tools

| Project | Content | Recorded checks |
| --- | --- | --- |
| [Coding practice toolkit](coding-practice-toolkit/README.md) | Annotated C/C++/Python examples, fixtures and VS Code execution/debugging tools | Sixty-six annotated programs, 255 fixture executions and Korean-path execution |
| [Basic algorithms across three languages](coding-practice-basics/README.md) | Aggregation, counting, sorting, BFS, DP and binary search | Twelve C/C++ builds, six Python syntax checks and eighteen executions |
| [Python practice solutions](python-practice-solutions/README.md) | Thirty-nine public exercises with an algorithm index | Sixty-five local tests and 4,190 solution calls |
| [Python foundations](python-foundations-practice/README.md) | Console examples and a standalone 50-question HTML exercise | Sixty-eight accepted answers, console checks and UI-state checks |

RTL outputs are compared with Python integer references. Firmware checks cover compilation, simulation and communication behavior; synthesis/place-and-route results are identified separately in each project. Short examples are in [examples](../예제_examples/README.md), instruction-level Arm/RISC-V and OpenOCD/GDB exercises are in [embedded-debug-labs](../예제_examples/임베디드디버깅_embedded-debug-labs/README.md), and [Programmers](../programmers/README.md) contains problem solutions and study records.
