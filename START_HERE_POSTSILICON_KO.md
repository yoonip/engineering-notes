# Post-Silicon Validation 통합 작업 인수인계서

**기준일:** 2026-12-27 (KST)  
**저장소:** [yoonip/engineering-notes](https://github.com/yoonip/engineering-notes)  
**원본 기준 커밋:** `9ae023207c02103b9408749b5a851b006ac96860`  
**원본 Git tree:** `f90534ca797d9620c3c547a7517b494c163a2771`  
**인수인계 전용 브랜치:** `handoff-post-silicon-20261227-9ae0232`  
**상태:** 원본 작업 파일을 보존하고, 다운로드 및 재개에 필요한 인수인계 자료만 추가한 스냅샷. main 브랜치의 기존 내용을 변경하지 않는다.

---

## 1. 이 패키지의 목적과 범위

이 프로젝트는 Post-Silicon Validation Engineer가 알아야 하는 컴퓨터 구조, Arm 및 시스템 소프트웨어, C 언어, 부트로더, Linux, 장치 드라이버, 메모리·DMA·캐시, AXI·PCIe·SerDes, 디지털 회로, 계측·전력·PVT·신뢰성, 검증 자동화와 실무 실패 분석을 학습하고 연결하기 위한 자료 모음이다.

**현재 대화에서 진행한 핵심 작업은 특정 보드에 종속되지 않는 개념 정리**이다. 기존에 60개 분야의 실행형 실습 계획 및 C/Python 모델을 작성했고, 이후 개념 문서를 68개 → 240개 → 360개 → 420개로 확장했다. 최신 문서만으로 모든 개념을 읽을 수 있도록 누적 통합하며 단계별로 이전 사본을 반복 배치하지 않았다.

전체 저장소의 기준 커밋을 보존하므로 개념 라이브러리 외에도 같은 저장소에 이미 올라가 있던 실습 코드, RTL, firmware, 검증 계획, 일부 원시 결과·도표·제출 자료, 다른 관련 프로젝트가 함께 들어 있다. 이 파일 전부를 현재 대화에서 새로 작성하거나 새로 실행했다는 의미는 아니다.

### 포함된 파일의 실제 범위

| 항목 | 원본 기준 |
| --- | ---: |
| 전체 Git 추적 파일 | 11,519개 |
| 원본 Git blob 바이트 합계 (압축 전) | 155,441,871 bytes |
| Post-Silicon 전용 영역 추적 파일 | 599개 |
| Post-Silicon 전용 영역 추적 바이트 | 3,298,342 bytes |
| 독립 개념 Markdown 문서 | 420개 |
| 핵심 개념 디렉터리 파일 (목차 포함) | 421개 |
| 개념 이해 예시 | 문서당 3개, 총 1,260개 |
| 면접형 질문·답변 | 문서당 1개, 총 420개 |
| 인수인계 추가 파일 | 4개 (이 문서, 상태 JSON, 전체 파일 manifest, 검사기) |
| 인수인계 스냅샷 전체 추적 파일 | 11,523개 |

위 수량은 기준 커밋의 Git tree 목록으로 확인한 값이다. 압축 파일의 최종 크기와 ZIP 내부 실제 바이트는 GitHub에서 아카이브를 내려받은 뒤 확인한다.

### 범위 밖에 있는 자료

- 다른 GitHub 저장소, 다른 채팅에서만 작업한 파일, 개인 PC/Ubuntu/보드의 아직 커밋되지 않은 파일은 이 저장소의 스냅샷만으로 백업되지 않는다.
- 기존 임시 실행 디렉터리, 저장하지 않은 원시 stdout/stderr, 생성 후 삭제된 intermediate build 산출물, 모든 내부 작업 공간의 원본을 복원할 수는 없다. 보존된 검증 기록과 코드를 포함하고 당시 작업 방법을 이 문서에 재구성했다.
- GitHub의 source ZIP에는 .git 객체 데이터베이스, 전체 branch/tag history, GitHub Actions 외부 보존 artifact, issue/PR discussion 등이 자동 포함되지 않는다. Git history까지 필요하면 아래 clone 및 bundle 방법을 사용한다.
- 제품 내부 비공개 설계, 개인 인증정보, 비밀 key, 계정 token 등은 인수인계 문서에 새로 넣지 않았다.
- 개념 문서의 가상 예시 및 분석은 실제 silicon 측정 결과나 외부 vendor가 인정한 결함으로 취급하지 않는다.

---

## 2. 압축을 푼 뒤 가장 먼저 할 일

1. GitHub에서 내려받은 **하나의 ZIP**을 짧은 경로에 압축 해제한다. 예: Windows의 `C:\psv\`, Linux/WSL의 `~/psv/`. 한글 경로 및 긴 파일 경로를 지원하는 도구를 사용한다. 압축 파일을 여러 차수로 다시 나눌 필요는 없다.
2. 이 문서가 있는 저장소 root를 작업 기준으로 삼는다. root의 원본 `README.md`는 그대로 유지되어 있다.
3. [Post-Silicon 전체 목차](PostSilicon검증_post-silicon-validation/README.md)와 [핵심 개념 420 통합 목차](PostSilicon검증_post-silicon-validation/핵심개념_core-concepts/README.md)를 연다.
4. Python 3.10 이상이 있으면 원본 파일의 누락·변경을 검사한다.

```powershell
# 압축을 푼 저장소 root에서 실행
py -3 VERIFY_HANDOFF.py
# 또는 Post-Silicon 전용 영역만 검사
py -3 VERIFY_HANDOFF.py --scope post
```

```bash
# Linux 또는 WSL
python3 VERIFY_HANDOFF.py
python3 VERIFY_HANDOFF.py --scope post
# 추출한 검사기를 사용하여 ZIP 자체를 읽기 전용으로 검사하는 것도 가능
python3 VERIFY_HANDOFF.py /path/to/downloaded.zip
```

전체 검사의 기대 원본 파일 수는 11,519, Post-Silicon 범위 검사는 599이다. 검사기는 파일 크기와 Git blob SHA-1(헤더 포함)을 계산해 manifest와 비교하며 결과 JSON을 표준 출력에 표시한다. 반환 code 0은 비교 대상 원본 파일의 일치, 1은 누락/불일치, 2는 입력 또는 검사 오류다. 새 인수인계 파일 네 개는 원본 manifest의 대상이 아니다. 이 검사는 파일 내용의 동일성 확인이며 실행 시험, 서명 검증, 파일 권한 및 추가 생성된 파일 전체의 검사가 아니다.

`HANDOFF_GIT_TREE.tsv`의 Git blob SHA-1: `5612214b481e3889a78b4fab32bc658a8fdd0d7d`.  
`VERIFY_HANDOFF.py`의 Git blob SHA-1: `bab98b53aa9f1e7a1d966cc06e9f69328dbc3b8d`.

검사기는 작성 환경에서 임시 fixture를 사용하여 Unicode 경로, 정상 directory/ZIP, Post-Silicon scope, 변조 및 누락 검출을 확인했다. 전체 GitHub ZIP의 실제 바이트에 대한 재검사는 다운로드 후 사용자의 환경에서 실행한다. Git checkout의 줄바꿈 변환이나 아카이브의 별도 export 규칙에 따른 차이는 원본 Git blob과 구별한다. 파일이 다르면 무조건 DUT 실패로 판정하지 않는다.

### Git 이력까지 이어서 작업하는 방법 (선택)

ZIP에는 .git이 없기 때문에 커밋 이력과 branch 기반 작업을 유지하려면 아래와 같이 Git을 이용한다. public 저장소의 내용을 읽는 작업이며 인증 token을 문서에 기록하지 않는다.

```bash
git -c core.autocrlf=false clone --branch handoff-post-silicon-20261227-9ae0232 https://github.com/yoonip/engineering-notes.git engineering-notes-handoff
cd engineering-notes-handoff
git log -n 10 --oneline
git status --short
git fsck --full
git switch -c resume-postsilicon
# 선택: 이 clone의 Git refs와 관련 이력을 한 파일에 백업
git bundle create ../engineering-notes-history.bundle --all
git bundle verify ../engineering-notes-history.bundle
```

이미 작업 중인 저장소에서는 별도 clone/worktree로 복구한다. 기존 main에 force push하지 않는다. 새로운 환경에서 repository URL, branch, commit, source tree를 확인하고 다른 작업자가 추가한 최신 main 변경 사항을 덮어쓰지 않는다.

---

## 3. 프로젝트 디렉터리와 각 산출물의 위치

| 경로 (저장소 root 기준) | 내용 | 원본 파일 수 |
| --- | --- | ---: |
| [핵심개념_core-concepts](PostSilicon검증_post-silicon-validation/핵심개념_core-concepts/README.md) | 420개 독립 개념 문서, 통합 README | 421 |
| [실행형실습_executable-labs](PostSilicon검증_post-silicon-validation/실행형실습_executable-labs/README.md) | 60개 분야 시험 계획, C11/Python/ARM, kernel module, runner, 검증 기록 | 15 |
| [기초와실무_core](PostSilicon검증_post-silicon-validation/기초와실무_core) | 컴퓨터 구조, 메모리·OS·기초 검증 | 17 |
| [심화검증_advanced](PostSilicon검증_post-silicon-validation/심화검증_advanced/README.md) | 심화 기능·실패 분석 및 통합 학습 | 29 |
| [펌웨어실무_firmware-practice](PostSilicon검증_post-silicon-validation/펌웨어실무_firmware-practice/README.md) | firmware 초기화, register, RTOS와 driver | 8 |
| [하드웨어실무_hardware-practice](PostSilicon검증_post-silicon-validation/하드웨어실무_hardware-practice/README.md) | 회로·전원·FPGA 및 예제 | 11 |
| [검증업무_validation-workflow](PostSilicon검증_post-silicon-validation/검증업무_validation-workflow/README.md) | 요구사항, 시험 설계, 템플릿 및 분석 코드 | 22 |
| [실무도구실습_validation-tool-labs](PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs/README.md) | C/Python host lab, Master Lab, field diagnostics, toolchain workbench | 52 |
| [실습_examples](PostSilicon검증_post-silicon-validation/실습_examples) | C/Python/SystemVerilog 학습 예제 | 10 |
| [그림과사진_figures](PostSilicon검증_post-silicon-validation/그림과사진_figures) | 그림·사진 | 3 |
| Post-Silicon root 파일 | 전체 목차, 기존 강좌 01~08, AX7015B 실습, 도구 정리 | 11 |

Post-Silicon 전용 영역 밖의 관련 프로젝트도 같은 전체 ZIP에 보존된다.

| 경로 | 저장소에 존재하는 관련 내용 |
| --- | --- |
| [프로젝트_projects](프로젝트_projects) | 독립 프로젝트 전체 |
| [ax7015b-post-silicon-validation](프로젝트_projects/ax7015b-post-silicon-validation) | AX7015B 관련 계획·RAM·기록 |
| [ax7015b-fpga-soc-lab](프로젝트_projects/ax7015b-fpga-soc-lab) | FPGA/SoC 관련 프로젝트 |
| [ax7015b-xdma-c2h-early-tlast](프로젝트_projects/ax7015b-xdma-c2h-early-tlast) | XDMA 관련 evidence·images·submission |
| [stm32-linux-post-silicon-validation](프로젝트_projects/stm32-linux-post-silicon-validation) | STM32 bare-metal polling, NVIC/DMA/EXTI, Linux kernel driver 자료 |
| [embedded-validation-lab](프로젝트_projects/embedded-validation-lab) | ARM·RISC-V·ESP32·STM32·host·RTL 등 |
| [fpga-validation-harness](프로젝트_projects/fpga-validation-harness) | Nexys4 DDR 관련 하네스 |
| [practical-silicon-lab](프로젝트_projects/practical-silicon-lab) | 실무 검증 프로젝트 |
| [uno-post-silicon-validation](프로젝트_projects/uno-post-silicon-validation) | firmware, host, debug, Linux, evidence |
| [실무검증 예제](예제_examples/실무검증_practical-validation) | DDR, ECC, CAN, CDC, I/O, RTOS, storage, firmware update 등 |
| [전자컴퓨터공학](전자컴퓨터공학_ece) / [반도체설계](반도체설계_semiconductor-design) / [현장계측과검증](현장계측과검증_measurement-validation) | 관련 개념의 추가 참고 자료 |

이 표는 경로와 프로젝트 존재 여부를 알려 주는 탐색용이다. 별도 프로젝트의 모든 실제 실행 이력을 이 인수인계 작성 과정에서 재검증하지는 않았다. 각 프로젝트 README, 결과 manifest, 원본 기록을 먼저 읽고 그 프로젝트의 요구사항과 evidence level을 확인한다.

---

## 4. 핵심 개념 420 — 작업 방식과 확장 이력

**주제당 Markdown 파일 하나**를 사용한다. 모든 독립 개념은 `PostSilicon검증_post-silicon-validation/핵심개념_core-concepts/`에 바로 배치하고 별도 하위 폴더를 생성하지 않는다. 기존 번호와 경로는 보존한다. 각 문서의 공통 구성:

1. 개념 정의 및 필요한 이유
2. 내부 구조와 흐름도
3. 서로 다른 세 가지 이해 사례 (수치/경계/오류 상황 등)
4. Post-Silicon 실무에서 관측해야 하는 근거와 오류 판단
5. 면접 질문 및 답변
6. 관련 개념의 상대 경로 및 공식 문서/참고 자료

모든 사례는 교육용으로 설계했다. 일부 수식·규격 설명은 특정 모델 및 조건에 한정된다. 실제 보드 동작이나 chip 내부 구현을 임의로 주장하지 않는다.

| 단계 | 추가 문서 | 누적 | 관련 커밋 |
| --- | ---: | ---: | --- |
| 실행형 기초 lab | 별도 60개 분야 계획과 코드 | — | [68b29c5](https://github.com/yoonip/engineering-notes/commit/68b29c53e28ff4879147e4e90d28006901eb056d) |
| 최초 독립 개념 | 68 | 68 | [afb270f](https://github.com/yoonip/engineering-notes/commit/afb270f6177ca7998d4d62c73df0b13eeb0cc57a) |
| 첫 확장 | 172 | 240 | [5d4ce49](https://github.com/yoonip/engineering-notes/commit/5d4ce49b418e51d50818e50683e6f19f6b63889f) |
| 두 번째 확장 | 120 | 360 | [407870c](https://github.com/yoonip/engineering-notes/commit/407870cd36dc7313516c68a73ff413719a7054ec) |
| 세 번째 확장 | 60 | 420 | [09b6c15](https://github.com/yoonip/engineering-notes/commit/09b6c153528f073c88d4b218d5b5dca2154e9ec3) |
| 전체 저장소 snapshot | 최신 상태 보존 | 420 | [9ae0232](https://github.com/yoonip/engineering-notes/commit/9ae023207c02103b9408749b5a851b006ac96860) |

위 단계들을 별도의 중복 버전으로 다시 복사하지 않는다. 전체 420개가 최종 통합 목차에 존재하며 번호가 01~420으로 이어진다. 이전 차수의 커밋은 이력 확인용이다.

### 우선 학습 경로

- Bring-up: 01 Bootloader, 02 ARM, 03 Bare-metal, 04 MMIO, 17 Clock/Reset, 89~95 boot/firmware, 160 First Silicon, 417 Memory Handoff.
- DMA/캐시: 08~12, 79~85, 109~128, 243~247, 284, 366~375, 398, 403, 407~408.
- PCIe/SerDes: 13~16, 129~148, 256~270, 374~379.
- Linux/driver: 05~07, 95~108, 316~330, 401~405.
- C/디버깅: 201~220, 391~400, 409~410.
- AI accelerator: 58, 189~195, 240, 289~290, 359~360.
- 신뢰성과 검증: 39~50, 61~68, 169~188, 286~300, 331~345, 418~420.

정확한 파일명·전체 주제는 [통합 목차](PostSilicon검증_post-silicon-validation/핵심개념_core-concepts/README.md)를 기준으로 사용한다. 현재 문서들은 모두 읽을 수 있는 독립 자료지만 모든 주제가 동일한 심화 수준인 것은 아니다. 향후 분량을 늘릴 때 단순히 같은 개념을 다시 제목만 바꾸어 작성하지 않는다.

---

## 5. 코드와 실제 검증 기록 — 완료한 것과 미실행한 것

### 5.1 현재 대화에서 작성한 실행형 실습

위치: `PostSilicon검증_post-silicon-validation/실행형실습_executable-labs/`.

| 파일 | 역할 / 이전 기록의 검증 상태 |
| --- | --- |
| `core_lab.c` | W1C, PCI config, 주소 변환, DMA cache 모델, AXI burst, IRQ, 실제 pthread SPSC ordering, memory pattern, CRC, timeout wrap, integer accelerator reference, ELF 확인: 12개 그룹 |
| `validation_lab.py` | zero-error BER 상한, Shmoo hole, reset sequence, setup/hold 계산, energy integral, result classification, ATE/SLT correlation, sequence check, parity, FIFO, PCI sysfs fixture: unittest 11개 |
| `arm_registers.c` | MMIO 접근 표현 및 DMB/DSB/ISB, Cortex-A9/A72/M7 architecture별 system register 예시; 교차 컴파일 전용 |
| `kernel/validation_counter.c` | 실제 Linux kernel module의 software-only counter misc device; 실제 장치 register mapping 없음 |
| `kernel/Makefile` | Kbuild module build |
| `run_host.sh` | GCC/Clang normal + ASan/UBSan, Python unittest, ARM target compile/readelf 확인 |
| `RESULTS.md` | 원래 실행 기록, tool version, Git blob SHA 및 검증 범위 |

저장된 [RESULTS.md](PostSilicon검증_post-silicon-validation/실행형실습_executable-labs/RESULTS.md)에 기재된 2026-12-25 이전 실행 결과:

- GCC 14.2.0, Clang 17.0.0 일반 build/run: 각 12/12 PASS.
- GCC 및 Clang ASan/UBSan build/run: 각 12/12 PASS.
- Python 3.13.5: 11 unittest PASS.
- Cortex-A9 (ARM ELF32), Cortex-A72 (AArch64 ELF64), Cortex-M7 (ARM ELF32) 교차 컴파일 및 ELF header 검사 PASS; ARM target 실행은 하지 않음.
- Linux headers 6.12.107+deb13-amd64에 대한 x86-64 kernel module build PASS; 모듈 load는 하지 않음.
- kernel module 초기 빌드의 no_llseek 관련 문제는 seq_file 방식으로 수정한 뒤 다시 빌드 성공.
- run_host.sh exit=0, 자동 재시도 없음.

위 결과는 저장소에 보존된 이전 기록이다. 이 인수인계 작업에서 전체 lab을 새로 재실행한 결과가 아니다. 실제 AXI/PCIe/DMA/DDR/SerDes hardware, QEMU 부팅, RTL simulation/formal 및 계측·ATE는 이 특정 초기 lab에서 NOT_RUN이었다.

### 5.2 재현 절차 (보드 없이)

Ubuntu/WSL Linux에서 GCC, Clang, Python 3.10 이상, GNU binutils, coreutils, pthread 개발환경 및 make를 준비한다. Windows native로 bash runner를 실행하기보다는 WSL/Linux를 사용한다.

```bash
cd 'PostSilicon검증_post-silicon-validation/실행형실습_executable-labs'
bash run_host.sh
# kernel headers가 실제로 설치된 Linux에서 compile-only:
make -C /lib/modules/$(uname -r)/build M="$PWD/kernel" W=1 modules
```

runner는 host model을 실행하고 임시 경로를 정리한다. ARM register 예제는 실제 MMIO로 임의 실행하지 않는다. kernel module load는 일반 host에서 자동으로 하지 않는다. 별도 VM 및 해당 실습 문서의 명시된 조건이 필요하다.

### 5.3 같은 저장소의 확장 도구 실습과 기타 기록

- [실무 도구 실습실](PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs/README.md): `dma_oracle.c`, `lab.py`, `test_lab.py`. 저장된 README에는 38개 실행 사례, Python 테스트 4개 및 SHA256 확인 기록이 있다. memcpy 모델은 실제 DMA가 아니다.
- [Master Lab](PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs/master-lab/README.md): `host_models.c`, `evidence.py`, `test_evidence.py`, `run_all.py`, synthetic AXI/latency/power/Shmoo CSV.
- [Field Diagnostics](PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs/master-lab/field-diagnostics): `diagnostics.py`, `file_compare.c`, `make_examples.py`, `run_all.py`, `test_diagnostics.py`, `verified-summary.json`.
- [Toolchain Workbench](PostSilicon검증_post-silicon-validation/실무도구실습_validation-tool-labs/master-lab/toolchain-workbench/README.md): CMake, `core_probe.c`, `queue_test.c`, `startup_m7.c`, `synthetic_m7.ld`, `vectors_m7.S`, `run_workbench.py`, `verified-summary.json`. 기존 README는 79단계 실행과 235개 결과 파일 해시 검증을 기록한다. 그 모든 임시 결과 파일이 Git에 실제 보존되어 있다고 단정하지 말고 파일 manifest와 summary를 대조한다.
- `실습_examples` 아래의 C/Python/SystemVerilog 예제와 `검증업무_validation-workflow/실습_examples` 아래의 DDR handoff, early UART, SPI boot 분석 코드도 모두 원본 tree에 포함된다.

### 5.4 검증 상태를 표시하는 규칙

| 상태 | 의미 |
| --- | --- |
| DOC_REVIEW | 개념/사양 설명 검토 |
| HOST_MODEL | host 환경의 교육용 또는 synthetic model 실행 |
| BUILD_PASS | 실제 compiler/linker build 성공, target 실행과 별개 |
| SIMULATION | 명시된 simulator/model 실행 |
| EMULATION | 가상 시스템/전용 emulator의 실행 |
| FPGA_HW | 실제 FPGA implementation에서 관측한 결과 |
| SILICON_HW | 해당 실제 target silicon에서 관측한 결과 |
| NOT_RUN / BLOCKED | 미실행/환경 또는 dependency 부족 |
| FAIL / INCONCLUSIVE | 판정 실패/증거 불충분 |

PASS는 해당 test oracle, 환경 및 실행 범위 안에서만 사용한다. 특히 모델의 PASS, 보드에서 link up, Linux enumeration, DMA completion, 데이터 일치, 고속 전기 계측 및 생산시험은 서로 다른 결과다.

---

## 6. 품질 검토와 아직 남은 작업

### 현재 완료
- 핵심 개념 01~420 작성 및 단일 디렉터리 유지.
- 이전 단계 원본 보존(기존 360개 문서의 Git blob 확인, 마지막 60개 추가).
- 통합 목차의 420개 고유 문서 링크/번호 검사, 마지막 차수 표본 9개 문서의 구조·내부 링크 검사.
- 초기 host model / cross-build / kernel module build의 보존된 검증 기록 확인.
- 원본 저장소 tree 전체 파일 목록과 해시 manifest 생성.
- 인수인계용 검사기의 fixture 실행 검증.

### 미완료·제한
- 420개 전체에 대한 모든 상호 링크와 기술 규격 문장의 독립 전문가 전수 검토는 완료되지 않았다.
- 외부 공식 링크의 최신 URL 유효성 전수 검사 및 PCI-SIG/JEDEC 등의 전체 표준 원문 검토는 미완료다. 링크는 추가 학습의 출발점이다.
- 개별 문서마다 실행 가능한 code example 2~3개, 별도 실제 실험, waveform/도표가 모두 구현되어 있는 상태는 아니다. 기본 형태는 개념 설명, ASCII 데이터 흐름 및 가상 사례이다.
- 다른 repository의 파일, 이전 세션의 미보존 임시 산출물, 실제 로컬 장비 상태는 확인되지 않았다.
- GitHub source ZIP을 작성 환경으로 직접 내려받는 네트워크 경로가 제한되어 전체 ZIP 바이트를 이곳에서 직접 검사하지 못했다. pinned tree와 export commit은 검증하고, 받은 ZIP은 검사기로 확인한다.

### 다음 작업 우선순위

| 우선순위 | 내용 | 종료 조건 |
| --- | --- | --- |
| P0 | archive 무결성 및 새 환경 재현 | manifest 원본 11,519개 일치 또는 차이 분석, baseline source revision 확정 |
| P1 | 개념 자료 기술 정확성 감사 | 중요 항목을 원문 규격과 대조하고 version·절/근거를 문서에 명시, 오류 수정 |
| P1 | 주요 30~60개 주제의 깊이 보강 | BootROM/ARM/MMIO/IRQ/cache/MMU/DMA/AXI/PCIe/SerDes/DDR/clock-reset 중심으로 그림·표·수치 계산·주석 있는 소프트웨어 예시 추가 |
| P1 | 실습의 독립 재현과 검증 | 호스트에서 가능한 코드만 compile/run, 결과와 명령·버전·해시 보존, 미실행은 명시 |
| P2 | 421번 이후 실제 누락 개념 추가 | 기존 420개 목차와 중복되지 않는 주제만 기존 폴더에 순차 추가 |
| P2 | 교차 계층 사례 학습 | 부팅 failure, PCIe enumeration→BAR→DMA→MSI→data integrity, reset/recovery, thermal/performance를 근거 기반으로 설명 |
| 별도 작업 | 실물 보드 프로젝트 또는 upstream issue | 명시적 요청과 실제 연결/재현 증거, 권한 및 안전 범위 확보 전에는 실행하거나 제보하지 않음 |

새 주제 수를 늘리는 자체가 목표는 아니다. 이미 존재하는 문서를 먼저 비교하고, 초보자가 이해하는 설명과 실무에서 필요한 정확한 구분, 실제 코드·명령의 의미 및 evidence를 보강한다.

---

## 7. 다른 AI/Codex/개발 환경에 전달할 작업 재개 프롬프트

아래 블록을 새로운 대화에 붙여넣고 이 ZIP 또는 저장소 clone을 함께 제공하면 된다.

```text
이 프로젝트는 Post-Silicon Validation 직무의 기술 학습·면접 대비·재현 가능한 검증 자료를 구축하는 engineering-notes 프로젝트이다. root의 START_HERE_POSTSILICON_KO.md, HANDOFF_STATE.json 및 Post-Silicon 전체 README를 가장 먼저 확인하라.

기준은 인수인계 ZIP에 있는 최신 통합 상태다. 핵심 개념 420개가 하나의 핵심개념_core-concepts 디렉터리에 있다. 각 주제는 독립 Markdown 문서 하나이고 README가 전체를 연결한다. 과거 차수별 복사본이나 주제별 새 폴더를 만들지 말라. 먼저 현재 파일과 목차를 직접 확인해 중복을 피하라. 다른 작업에서 추가한 파일은 삭제하지 말고 최신 branch 상태와 diff를 확인하라.

이번 작업 범위는 실제 보드 실습이 아니라 개념 중심이다. 기존 개념의 설명·그림·관계도·표·정확한 기술 용어·실무 사례·수치 예시·면접 질문을 풍부하게 보강하고, 필요하다면 host에서 실행 가능한 C/Python 예제와 주석을 추가하라. 별도 요청 없이 물리 보드 설정, flash, reset, kernel module load, raw device access를 하지 말라. 물리 실험과 다른 실험을 섞지 말라.

실제로 실행할 수 있는 코드가 있다면 환경과 expected/actual, exit code, source hash를 기록하라. build, host model, simulator, emulation, FPGA, 실제 silicon의 검증 수준을 정확히 구분하라. 미실행 상태를 PASS로 표시하지 말라. 공식 문서로 확인한 내용만 인용하고 모르는 제품 내부 구현을 추정하지 말라.

앞으로 추가 작업은 한두 항목씩 멈추지 말고 한 번의 요청에서 가능한 최대 범위를 완성한 뒤 코드·문서·목차·내부 링크·중복과 실제 실행 결과를 검토하라. 사용자가 추가 지시하지 않아도 현재 턴 안에서 가능한 작업은 진행하되, 실행하지 못한 작업은 정확하게 표시하라. 기존 01~420 번호를 보존하고 새 개념이 필요한 경우 421번부터 추가하라. 주제 수 늘리기보다 실제 이해와 깊이를 우선하라. 한국어를 기본으로 하고 기술 용어는 영어 원어와 한글 설명을 병기하라.

GitHub에 반영할 때는 저장소를 확인하고 최신 main과 충돌하지 않도록 일반 commit/branch workflow를 사용하라. 기존 자료를 삭제하거나 force push하지 말라. 최종 결과는 통합 경로, 실제 추가·수정 파일 수, 검증 범위, 제한 사항 및 commit ID를 제시하라.
```

---

## 8. 인수인계 파일 자체의 역할

- `START_HERE_POSTSILICON_KO.md`: 통합 설명, 상태, 이력, 경로, 재개 지침(이 파일).
- `HANDOFF_STATE.json`: 새 환경에서 읽을 수 있는 기계 판독 상태와 다음 작업 규칙.
- `HANDOFF_GIT_TREE.tsv`: 원본 기준 Git tree의 모든 11,519개 파일별 SHA-1, mode, byte 크기 및 상대 경로.
- `VERIFY_HANDOFF.py`: ZIP 또는 추출한 root에서 manifest의 원본 파일 내용을 읽기 전용으로 비교.

전용 브랜치에는 위 4개 파일만 새로 추가한다. 그 밖의 원본 경로는 기준 커밋의 내용과 mode 그대로 유지한다. 작업을 다시 이어 나갈 때 최신 통합본과 인수인계 문서를 이용하고 이전 단계의 사본을 각각 내려받아 합칠 필요는 없다.
