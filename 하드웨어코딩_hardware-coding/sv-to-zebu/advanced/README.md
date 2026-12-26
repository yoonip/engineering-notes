# 고성능 읽기 경로의 설계와 검증

128비트 AXI4 읽기 경로에서 출발해 회로의 동시성, 검증 종료 조건, 메모리 지연, 전원 전환과 소프트웨어의 책임을 연결합니다. 16 KiB를 읽는 데 6 µs면 충분한지 계산하고, 동작하는 설계와 의도적으로 망가뜨린 설계 양쪽을 검사합니다.

[심화 교재 PDF](설계검증_advanced.pdf) · [60개 조건 비교 화면](performance.html) · [기준 회귀 결과](VALIDATION.md) · [개인 설계 기록](REVIEW.md) · [기초편 00~20장](../README.md)

![네 슬롯과 클록 경계를 통과하는 메모리 읽기](figures/path.svg)

## 첫 실행

`advanced` 디렉터리에서 Bash, GNU Make, Icarus Verilog와 Python 3을 사용합니다. 확인한 버전은 [검증 기록](VALIDATION.md)에 있습니다. 처음이라면 [Ubuntu 준비](../chapters/01-ubuntu.md)를 먼저 진행하세요.

```bash
make plan integrated
make epoch
make open faults
make matrix
make formal synth timing
make review
```

첫 두 줄에서는 버스트 분할 결과와 오류 플래그가 조용한 데이터 오염 사례를 봅니다. `make open faults`에는 Yosys가 필요하지 않습니다. `formal`과 `synth`, 이를 포함하는 `review`에는 Yosys가 필요합니다. YoWASP를 설치했다면 `make review YOSYS=yowasp-yosys`로 실행하세요. 로그와 파형은 `build/`에 생깁니다. PDF와 비교 화면은 내려받은 뒤 열면 됩니다.

## 공부할 순서와 각 단계의 제출물

| 순서 | 읽을 내용 | 직접 남길 근거 |
|---|---|---|
| 21 | [읽기 계약과 페이지 경계](chapters/21-design.md) | 첫 주소와 마지막 바이트 계산표 |
| 22 | [ID 할당과 순서 복원](chapters/22-axi-engine.md) | 발행·수신·은퇴 시점의 점유표 |
| 23 | [응답 교차와 오류 격리](chapters/23-axi-verification.md) | 첫 실패 위치와 오류 주입 로그 |
| 24 | [서로 다른 클록과 FIFO](chapters/24-cdc.md) | 포인터와 빈자리의 파형 |
| 25 | [리셋과 물리 제약](chapters/25-reset.md) | 이전 응답 재유입의 반례 |
| 26 | [UVM 재생과 독립 비교기](chapters/26-uvm.md) | 입출력 순서표와 세대별 기대값 |
| 27 | [커버리지와 승인 보류](chapters/27-closure.md) | 교차 조합의 누락·제외 근거 |
| 28 | [조합 증명과 귀납법](chapters/28-formal.md) | 증명 전제와 지정된 실패 입력 |
| 29 | [합성, 타이밍과 저장소](chapters/29-timing.md) | 메모리 비트 수와 두 코너 계산 |
| 30 | [성능 실험과 병목](chapters/30-performance.md) | [측정표](results/measurements.csv)와 변경 권고 |
| 31 | [Ubuntu, VCS와 ZeBu 분할](chapters/31-emulation.md) | 호스트·하드웨어 경계와 실행별 서명 |
| 32 | [DMA 소유권과 완료](chapters/32-system.md) | 장치·CPU가 보장할 순서 |
| 33 | [ECC와 부분 쓰기 경쟁](chapters/33-ecc.md) | 잘못된 정정과 스크럽 충돌 사례 |
| 34 | [저전력 제어](chapters/34-power.md) | 격리 전 배출과 비정상 복구 |
| 35 | [캐시의 쓰기 권한과 데이터 최신성](chapters/35-coherence.md) | 상태 탐색과 가장 짧은 반례 |
| 36 | [최종 설계 심사](chapters/36-review.md) | 수정안, 검증 비용과 보류 사유 |

## 무엇을 바꿔서 다시 측정할까요

![대기 시간과 FIFO 깊이 비교](figures/depth.svg)

기준 시험은 5.331 µs에 끝납니다. 메모리 대기 96주기에서는 FIFO가 한 번도 막히지 않아도 7.726 µs가 걸리는 조건이 있습니다. [통합 시험](core/tb_system.sv)에서 원인을 찾아보세요. 이어서 슬롯을 확장할 때 달라질 ID 폭, 메모리 크기, 검사기의 기대값을 직접 설계합니다.

[UVM](dv/replay.sv)은 기록을 재생하는 예제입니다. [장비 실행기](emu/flow.sh)는 현장 설정이 필요한 예시입니다. 둘 다 상용 실행 결과는 별도로 확보해야 합니다. [ECC](ras/ecc_bank.sv), [전력 제어기](power/power_ctrl.sv), [캐시 모델](coherence/directory.py)은 독립 실습입니다.
