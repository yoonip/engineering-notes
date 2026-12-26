# 실제로 연결한 IP와 검증 모델

최상위 [study_soc](rtl/study_soc.sv)에서 시작합니다. 경로 앞의 `dut`는 통합 시험기의 인스턴스이고 보드에서는 `hw.chip`으로 바뀝니다. 합성 전 빌드 목록에는 [주변장치 12개 파일](periph/io.f)과 [시스템 16개 파일](rtl/system.f)이 있습니다. 파일 하나에 여러 모듈이 들어가는 경우도 있습니다.

| 기능 | 설계에서 찾는 위치 | 검증 방법 |
|---|---|---|
| 32비트 제어와 부트 ROM | `cpu`와 `cpu.rom` | [기계어 생성](cpu/assemble.py), 정상·잘못된 명령, 실패 PC |
| 4입력 중재기 | `rr`의 하위 두 요청 | CPU와 디버그 동시 접근 |
| APB3, AXI4-Lite 은행 | [io_hub](periph/io_hub.sv) | ID, SCRATCH, RO 쓰기 거절과 정지 |
| 동기 RAM | `io` 안의 16워드 저장소 | 전체 주소 쓰기와 읽기 |
| FIFO, tick, PWM | [io_devices](periph/io_devices.sv) | FIFO 포화, 16클록 펄스 계수 |
| UART 송수신, SPI | `io.devices`와 외부 루프백 | 데이터, 시간 초과, 정지 비트, 반전 MISO |
| 두 포화 연산기 | satadd, sat8 | 부호와 포화 여부 대조 |
| Gray, 레인 압축, 패턴, 곱셈, 비트 수, 우선순위 | [추출기](periph/patterns.py)의 7개 모듈 중 나머지 6개 | 샘플 승인, 바이트 순서와 결과 상태 |
| ECC 인코더·디코더·은행 | `ecc.bank` | CPU의 하위·상위 쓰기와 시험기의 단일·이중 오류 |
| AXI 읽기, 4 KiB 분할과 순서 복원 | `dma.path` | 세 버스트, 32개 응답, 31번의 ID 변경 |
| 패턴 ROM | `dma.rom` | SLVERR와 데이터 변형 구분 |
| 비동기 FIFO 두 개 | `dma.path.bridge`와 `dma.back` | 4종 클록, 진행 중 리셋 |
| 윈도 필터 | `dma.sink.fir` | 512개 입력과 512개 출력의 독립 계산 |
| 전력 상태 제어 | `dma.pm` | 진행 중 절전, 배출, 격리, 복귀 |

## 합성 대상과 별도의 실험

- [기존 보드 배선](../labs/board/regs_wrap.v)은 같은 AXI4-Lite 은행의 포트명과 주소 폭을 바꿉니다. SoC에서는 은행을 직접 연결하고 [새 보드 배선](emu/soc_board.sv)으로 외부 경계를 정의합니다.
- 이전의 트랜잭션 클래스, 다형성, 커버리지, 인터페이스 관찰기와 테스트벤치는 검증 예제입니다. 동적 검증은 [UVM 환경](dv/soc_uvm.sv)에서 수행합니다. 단독 RAL과 모든 기초 시험기를 동시에 인스턴스화하지 않습니다.
- [두 코어 캐시 모델](../advanced/coherence/directory.py)과 [소유권 모델](../advanced/tools/ownership.py)은 `make models`로 재실행합니다. 이들은 현재 단일 코어의 하드웨어 캐시나 OS 드라이버가 아닙니다.
- 기존 단독 읽기 경로는 16 KiB를 시험했습니다. 통합 설계는 바이트 직렬화와 펌웨어 검사를 관측하도록 512바이트의 별도 시나리오를 씁니다. 두 완료 시간을 직접 비교하지 마십시오.
