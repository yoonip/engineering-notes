# SystemVerilog에서 ZeBu까지 | Digital IP design and verification

카운터가 한 번 멈춘 이유를 파형에서 찾고, UART의 시작 비트와 SPI의 클록 에지를 정하며, 여러 IP의 동작을 UVM으로 비교합니다. 마지막에는 같은 APB 요청을 여러 실행 환경에서 검사하고 장비에 매핑할 회로의 경계를 정합니다.

[처음부터 읽기](chapters/00-start.md) · [주제별 학습 순서](STUDY.md) · [인쇄용 PDF](실습교재_lab-manual.pdf) · [기초 용어](GLOSSARY.md) · [실행한 범위와 결과](VALIDATION.md)

[심화편 21~36장 · 고성능 읽기 경로 설계와 검증](advanced/README.md) · [심화 PDF](advanced/설계검증_advanced.pdf) · [60개 실험 조건 비교](advanced/performance.html)

[SoC 통합편 37~48장 · CPU 부팅부터 UVM과 ZeBu 실행 경계까지](soc/README.md) · [통합 PDF](soc/SoC_통합설계와_UVM_검증.pdf) · [브라우저 실행판](soc/board.html) · [줄별 해설](soc/source.html)

![대기와 완료 에지를 나란히 보는 APB 쓰기](figures/04.svg)

## 먼저 한 번 실행하기

[Ubuntu 설치와 작업 폴더 준비](chapters/01-ubuntu.md)를 따라 `sv-to-zebu` 폴더로 이동합니다. Icarus Verilog, GNU Make, C 컴파일러와 Python 3을 사용합니다.

```bash
make intro
make open
make sweep
python3 emulation/compare.py --self-test build/bridge.log
```

[파형 연습실](waveforms.html)을 내려받아 브라우저로 열면 카운터·APB·AXI4-Lite의 상태 변화를 한 클록씩 볼 수 있습니다. AXI의 555 ns에서 SCRATCH가 바뀌어도 RDATA가 그대로 남는 이유를 찾아보세요.

## 실행할 예제 선택하기

| 대상 | 실행 명령 | 코드 |
|---|---|---|
| 카운터와 트랜잭션 | `make intro negative model` | [기초 예제](labs/intro) |
| SystemVerilog 설계 패턴 | `make sv-examples` | [폭, FSM, 파이프라인](systemverilog/rtl) |
| 저장·중재·산술·PWM | `make ip` | [RTL과 자동 검사](ip) |
| UART와 SPI | `make serial WAVES=1` | [UART](ip/uart.sv) · [SPI](ip/spi.sv) |
| 버스와 스트림 | `make apb axi stream` | [APB3](labs/apb) · [AXI4-Lite](labs/axi) · [필터](stream) |
| C 모델과 결함 검출 | `make board fault` | [레지스터 모델](labs/board) · [결함 모형](checks) |
| 에뮬레이션 전 포트 검사 | `make bridge` | [계층 경계와 로그 비교](emulation) |
| SV 검증 환경과 UVM | `make sv-advanced verify-sv uvm` | [검증 언어](systemverilog/verification) · [UVM 기초](labs/uvm) |
| 복수 에이전트와 RAL | `make uvm-patterns uvm-ral` | [고급 UVM](uvm) |

마지막 두 행에는 VCS 환경이 필요합니다. `make open`은 상용 도구를 호출하지 않습니다. 실제 ZeBu 컴파일에는 설치 환경에 맞는 프로젝트 설정이 필요하며, 실행에는 장비 할당이 추가로 필요합니다. [기록지](labs/zebu/evidence.md)에 각 단계의 결과를 나누어 기록합니다.

## 분야별로 읽기

### 언어와 RTL

| 장 | 실습 주제 |
|---|---|
| [00. 한 번의 레지스터 쓰기로 보는 전체 과정](chapters/00-start.md) | 학습 경로와 주소표 |
| [01. Ubuntu에서 컴파일하고 파형을 여는 첫 실습](chapters/01-ubuntu.md) | 터미널과 컴파일 |
| [02. 클록 한 번에 바뀌는 상태를 설계하기](chapters/02-rtl.md) | 파형·할당·주기 계산 |
| [03. 비트에서 트랜잭션까지](chapters/03-transactions.md) | 데이터 모델과 재현 |
| [17. SystemVerilog 설계 패턴과 자동 비교](chapters/17-sv-patterns.md) | 비트 연산·FSM·파이프라인 |
| [18. 인터페이스와 객체로 검증 환경 만들기](chapters/18-sv-advanced.md) | 인터페이스·제약·다형성 |

### 디지털 IP와 인터페이스

| 장 | 실습 주제 |
|---|---|
| [15. FIFO와 중재기, 메모리와 연산 IP 설계](chapters/15-ip.md) | FIFO·중재기·RAM·PWM·포화 연산 |
| [16. UART와 SPI로 직렬 데이터 주고받기](chapters/16-serial.md) | 프레임과 타이밍 |
| [04. APB3로 레지스터 IP를 설계하고 검증하기](chapters/04-apb.md) | 대기·주소·오류 처리 |
| [05. AXI4-Lite IP에서 주소와 데이터를 짝짓기](chapters/05-axi.md) | 채널 분리와 바이트 쓰기 |
| [11. AXI4-Stream 필터로 흐름 제어와 처리율 측정하기](chapters/11-stream.md) | AXI4-Stream 필터 |
| [09. Zynq 보드에서 C 코드와 AXI 파형 연결하기](chapters/09-fpga.md) | Zynq·Vivado·ILA |

### 검증과 에뮬레이션

| 장 | 실습 주제 |
|---|---|
| [06. 제약 무작위 검증과 SVA로 놓친 조건 찾기](chapters/06-verification.md) | 제약·단언·커버리지 |
| [07. UVM으로 APB 검증 환경 조립하기](chapters/07-uvm.md) | 시퀀스·드라이버·스코어보드 |
| [19. 두 APB 장치를 병렬로 검증하는 UVM 패턴](chapters/19-uvm-patterns.md) | 가상 시퀀스·분석 FIFO |
| [20. UVM RAL로 레지스터의 기대값과 실제 상태 비교하기](chapters/20-uvm-registers.md) | 레지스터 어댑터·예측기 |
| [08. 실패한 전송 한 건을 파형에서 역추적하기](chapters/08-debug.md) | 결함 주입과 파형 분석 |
| [10. Ubuntu에서 VCS 기준 실행부터 ZeBu까지](chapters/10-zebu.md) | VCS·V2VX·ZeBu |

### 검출·기록·종합 과제

| 장 | 실습 주제 |
|---|---|
| [12. 결함을 검출하는 입력 패턴과 제조 시험](chapters/12-evidence.md) | 결함 검출 패턴 |
| [13. 실험 결과를 다시 설명할 수 있게 기록하기](chapters/13-portfolio.md) | 시험 결과와 재현 절차 |
| [14. 종합 과제 · 이벤트를 놓치지 않는 레지스터 IP](chapters/14-capstone.md) | 이벤트 레지스터 설계 |

[언어와 인터페이스 규격](REFERENCE.md)에서 장치별 동작과 프로토콜 규칙의 차이를 확인하세요. 직접 실행할 때는 `python3 tools/record.py apb --wait 3`처럼 명령과 결과를 기록할 수 있습니다. `build`와 `evidence/private`는 Git 추적 대상에서 제외됩니다.
