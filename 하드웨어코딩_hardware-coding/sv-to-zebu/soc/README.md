# 단일 코어 SoC 설계와 UVM 검증

CPU가 부팅하면 APB와 AXI4-Lite 레지스터를 읽고 UART·SPI·메모리·계산 장치를 검사합니다. 이어서 AXI4로 512바이트를 읽어 다른 클록에서 필터링하고, 합계를 검산한 뒤 절전과 복귀까지 수행합니다.

[통합 교재 PDF](SoC_통합설계와_UVM_검증.pdf) · [회로 실행판](board.html) · [코드와 줄별 해설](source.html) · [통합 IP 목록](INTEGRATION.md) · [검증 기록](VALIDATION.md)

![CPU, 디버그 포트, 주변장치, AXI4 읽기 및 두 방향 클록 변환](figures/architecture.svg)

## 설치 없이 부팅 확인하기

[board.html](board.html)과 [source.html](source.html)을 각각 GitHub의 Download raw file 단추로 저장한 뒤 최신 Chrome 또는 Edge에서 여세요. 각 파일은 다른 자료나 서버 없이 동작합니다. 브라우저에서 소비 클록을 바꿔 시작하고, 코드 해설에서 `can_start`를 검색해 어떤 조건에서 전송이 허용되는지 확인하세요.

실행판은 Yosys로 합성한 보드의 두 상태 논리식을 계산합니다. 사용자가 바꾼 SystemVerilog와 UVM을 새로 검증하려면 아래 도구를 실행해야 합니다. 소스 해설에는 발행 시점의 49개 파일, 3,447줄이 들어 있습니다.

## 전체 프로젝트 실행하기

이 디렉터리는 앞에서 설계한 [개별 IP](../ip), [버스](../labs), [심화 RTL](../advanced)과 [필터](../stream)를 상대 경로로 참조합니다. `soc`만 복사하면 이전 설계를 찾을 수 없습니다. 최초 실행은 [도구 준비와 검증 범위](chapters/46-tools.md)를 참고하세요.

```bash
git clone --depth=1 https://github.com/yoonip/engineering-notes.git
cd engineering-notes/하드웨어코딩_hardware-coding/sv-to-zebu/soc
make boot
make open
```

| 명령 | 실행할 작업 |
|---|---|
| `make boot` | 원본 RTL 부팅, 표본별 대조, 버스 기록, VCD, 복구 시험 |
| `make open` | Icarus 및 Python 회귀, CPU·주변장치 단독 시험, 경합과 결함 주입 |
| `make synth` | Yosys로 보드 경계 구조 점검과 AIGER 생성 |
| `make review` | 공개 RTL 회귀와 브라우저 회로 재생성. UVM은 별도 명령 |
| `make reader` | 소스와 해설을 묶어 HTML 재생성. 소스를 고치면 행별 해설도 검토 |
| `make verilate` | Verilator 5.054와 UVM 2020.3.2로 정상 및 결함 시험 3종 |
| `make uvm-negative` | VCS의 UVM 1.2를 사용하는 현장용 교차 검사 |
| `bash emu/flow.sh check` | 실제 장비와 동일한 하드웨어 후보를 Icarus로 시뮬레이션 |

```bash
# UVM_SRC는 압축을 해제한 Accellera 라이브러리의 src 디렉터리입니다.
export UVM_SRC="$HOME/eda/1800.2-2020.3.2/src"
make verilate UVM_ARGS="--jobs 4"
```

## 처음부터 순서대로 공부하기

| 장 | 실습 | 남길 근거 |
|---|---|---|
| 37 | [전체 구조와 주소표](chapters/37-architecture.md) | 요청자부터 응답자까지 배선 |
| 38 | [RV32I 일부를 구현한 코어](chapters/38-cpu.md) | PC와 레지스터의 변화 |
| 39 | [147워드 펌웨어](chapters/39-firmware.md) | 부팅 명령과 오류 경로 |
| 40 | [APB와 AXI4-Lite 변환](chapters/40-bus.md) | 실제 승인 에지 |
| 41 | [직렬 포트와 주변장치](chapters/41-peripherals.md) | 시간 초과와 정상 복구 |
| 42 | [AXI4 읽기와 필터](chapters/42-dma.md) | 3개 버스트와 512개 표본 |
| 43 | [통합 시험 및 복구](chapters/43-integration.md) | [실제 부팅 기록](results/boot.csv), 첫 실패 시점 |
| 44 | [UVM 드라이버와 모니터](chapters/44-uvm.md) | CPU와 디버그 포트의 동시 처리 |
| 45 | [스코어보드 판정](chapters/45-coverage.md) | 8개 관측 목표와 세 결함 검출 |
| 46 | [무료 검증 도구](chapters/46-tools.md) | 설치 버전과 실제 동적 실행 로그 |
| 47 | [VCS 및 ZeBu 경계](chapters/47-zebu.md) | 장비를 갖춘 환경에서 컴파일과 실행 |
| 48 | [브라우저 회로 계산](chapters/48-browser.md) | 네 소비 주기의 부팅 결과 대조 |

![제어 클록 984회에 걸친 실제 실행 구간](figures/boot.svg)

## 검증의 경계

무료 도구에서 실제 Icarus 부팅, Verilator UVM 정상 실행과 검사기 변형, Yosys 합성 모델의 네 가지 클록 조건을 확인했습니다. UVM은 39개 디버그 접근을 검사하고 그중 6개의 오류 응답을 기대했습니다. 정상 로그의 경고 2건, 오류·치명 보고 0건을 [실행 기록](results/normal.txt)에 남겼습니다.

제어 코어는 RV32I의 일부만 지원합니다. ROM은 주소 기반 패턴이며 전력 피드백은 동작 모델입니다. 두 코어 캐시 실험은 별도 Python 모델입니다. 상용 VCS 실행, ZeBu 장비 컴파일·구동 및 물리 구현은 완료하지 않았습니다. [앞선 교재](../README.md)와 [심화편](../advanced/README.md)으로 돌아가 개별 회로의 가정도 함께 확인하세요.
