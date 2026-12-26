# 31. Ubuntu에서 같은 자가 검사를 시뮬레이터와 ZeBu에 연결하기

긴 하드웨어 실행에서 최초 오류를 찾으려면 호스트에 모든 비트를 전달할 필요가 있을까요? 1,024개의 페이로드를 매번 경계 밖으로 보내는 대신, 하드웨어 안에서 주소별 기대값을 확인하고 처음 불일치한 번호와 최종 상태를 읽어 봅니다.

## 31.1 무엇을 어디에 둘지 먼저 정합니다

| 경계 | 구현 | 책임 |
|---|---|---|
| 호스트 | [tb_host.sv](../emu/tb_host.sv) | 두 클록과 공통 리셋, 시작, 감시 한도, 결과 출력 |
| 하드웨어 후보 | [probe.sv](../emu/probe.sv)의 `tb_host.hw` | 요청 한 건, 합성 가능한 응답기와 비교기, 최초 오류 보존 |
| 실제 설계 | `tb_host.hw.dut` | 분할, AR과 R 처리, 순서 복원, 클록 경계 |
| 실행 뒤 검사 | [compare.py](../emu/compare.py) | 독립적인 결과 서명 계산, 누락 및 중복 결과 거부 |

`probe`는 메모리 응답기를 의도적으로 단순하게 두었습니다. `active=1`이면 다음 AR을 받지 않고 현재 버스트를 끝냅니다. 여러 버스트를 ID별로 교차 반환하는 성능은 [30장](30-performance.md)에서 시험합니다. 여기의 목표는 두 실행 환경에서 같은 전송을 확인하고 오류가 생긴 최초 위치를 좁히는 것입니다.

시작 입력은 메모리 클록에 맞춰 리셋 해제 후 8주기를 기다렸다 올리고 유지합니다. `requested`가 한 번 승인된 뒤 반복을 차단합니다. 다시 실행할 때는 리셋부터 시작합니다. `done`과 `first_bad`는 소비기 클록 영역, `bursts`와 `protocol_fault`는 메모리 영역입니다. 여기서는 완료 후 안정된 결과만 호스트가 읽습니다. 버스 레지스터로 옮기려면 스냅숏 요청과 수락을 왕복시켜 같은 세대의 결과를 잡아야 합니다.

## 31.2 Ubuntu의 공개 도구로 기준점을 만듭니다

이후 명령은 `advanced`에서 실행합니다. 처음 설치한다면 [Ubuntu 준비](../../chapters/01-ubuntu.md)를 먼저 읽으십시오. 독립 PC에서는 다음과 같이 시작할 수 있습니다. 공용 서버는 관리자가 제공하는 환경을 사용합니다.

```bash
sudo apt update
sudo apt install make iverilog python3 git
git clone --depth=1 https://github.com/yoonip/engineering-notes.git
cd engineering-notes/하드웨어코딩_hardware-coding/sv-to-zebu/advanced
make probe
bash emu/flow.sh check
```

빌드 경로에 공백이 있거나 설치된 도구가 비ASCII 경로를 처리하지 못한다면 `advanced` 전체를 영문 경로로 복사해 실행합니다. 실행기는 `build/emu`에 매번 새 하위 폴더를 만듭니다. `RUN_DIR`가 가리키는 곳에서 `sources.f`, `inputs.sha256`, `run.log`와 `trace.ok`를 확인합니다. 입력 체크섬에는 로컬 경로가 포함되므로 외부 공유용으로 그대로 올리지 마십시오.

```text
PROBE count=1024 bursts=65 failed=0 first_bad=2047 sig=7fffbfe8 fault=0
```

정상 결과의 2,047은 11비트의 모든 비트가 1인 미발생 표시입니다. 서명은 32비트 누산기를 왼쪽으로 한 비트 순환한 뒤 각 출력의 하위 32비트를 더하고 넘침을 버립니다. 이 서명은 충돌할 수 있습니다. 하드웨어 내부에서는 네 개의 32비트 조각과 오류 및 마지막 표시를 별도로 비교합니다. `make probe`는 4상태 시뮬레이션에서 내부 X까지 검사하고, 주입 버전에서 주소 `0x11260`의 최하위 비트를 뒤집어 `first_bad=39`를 요구합니다. 내부 계층 참조를 쓰는 X 감시는 장비 분할용 빌드에서 제외합니다.

## 31.3 상용 실행 환경의 단계별 중단 기준

[실행 스크립트](../emu/flow.sh)는 한 가지 설치 형태를 위한 예시입니다. [Synopsys ZeBu 시스템 소개](https://www.synopsys.com/verification/emulation-prototyping/emulation/zebu-server.html)와 [인터페이스 구성](https://www.synopsys.com/verification/emulation-prototyping/hav-interface-solutions.html)은 제품의 기능을 설명합니다. 구체적인 컴파일 인수, 생성물 이름, 클록 선언, 장비 예약법은 설치된 릴리스와 현장의 승인된 예제를 기준으로 확인하십시오. 이 저장소에는 상용 도구, 라이선스, 장비 설정 파일, 예약 권한이 포함되지 않습니다.

### 1단계 · 도구와 호스트 자격 확인

```bash
command -v vcs
command -v zCui
vcs -help | head
zCui -help | head
bash emu/flow.sh vcs
bash emu/flow.sh v2vx
```

VCS 단계에서는 같은 목록에 `-full64 -sverilog -top tb_host`를 적용하여 `simv`를 만듭니다. 분할 사전 점검은 `-Xhwcosimtest=v2vx -Xhdl_cosim_dut tb_host.hw`를 쓰는 설치를 가정합니다. 해당 옵션이 지원되지 않으면 릴리스 문서의 동등한 흐름을 확인합니다. 이 단계가 성공해도 실제 장비의 매핑과 실행은 별개의 증거가 필요합니다.

### 2단계 · 프로젝트와 회로 경계 일치

현장 프로젝트의 복사본에서 소스 목록은 실행기가 내보내는 `PROBE_LIST`, 프로젝트 루트는 `PROBE_ROOT`, 실행 폴더는 `PROBE_OUT`에 대응시킵니다. UTF가 환경 변수를 자동으로 읽는다고 가정하지 마십시오. 설치 예제의 문법에 맞게 연결하고 컴파일 로그에서 여섯 파일과 최상위 인스턴스가 실제로 선택됐는지 확인합니다.

- `clk`는 4 ns, `out_clk`는 5 ns입니다. 호스트 발생기와 장비 클록 자원이 같은 신호를 중복 구동하지 않도록 설정합니다. 클록 변환이 필요하면 하드웨어의 두 클록 비율과 리셋 대기를 다시 시험합니다.
- 하드웨어 경계는 `tb_host.hw`입니다. 지연문, 파일 입출력과 종료 판단은 호스트 쪽에 둡니다. `probe` 안에 비동기 읽기 메모리가 원하는 구조로 매핑되었는지 보고서에서 확인합니다.
- 선택 관찰점은 `requested`, `bursts`, `live`, `head_id`, `written`, `wfull`, `rempty`, `seen`, `failed`입니다. 대용량 메모리의 전 주소를 먼저 추적하면 자원과 추적 창을 소모합니다.

### 3단계 · 컴파일과 장비 실행

```bash
export ZEBU_UTF=/absolute/path/to/configured_project.utf
bash emu/flow.sh compile
# 위 실행에서 출력한 BUILD_READY의 절대 경로를 사용합니다.
BUILD_DIR=/absolute/path/to/compile.directory
bash emu/flow.sh run "$BUILD_DIR"
```

컴파일은 `zCui -u "$ZEBU_UTF" -c -n -w "$out/zcui.work"` 형식을 가정합니다. 위 경로 두 개는 각 실행 환경에 맞게 지정합니다. 올바른 프로젝트가 선택된 뒤 `simv`와 `zcui.work/zebu.work`가 있어야 다음 단계로 넘어갑니다. 컴파일과 실행 사이에 `inputs.sha256`과 `binary.sha256`의 파일이 달라지면 중단합니다. 장비 예약이 유효한 환경에서만 `run`을 실행합니다. 이 예시는 `./simv "+zebu.work=..."`에 빌드 경로를 넘깁니다. 배치 시스템의 제출 명령이나 예약은 자동화하지 않습니다.

장비가 특정 트랜잭터나 별도 런타임을 요구한다면 해당 어댑터에서 시작과 종료 계약을 유지합니다. 예약 시간, 배치 대기 시간, 컴파일 시간과 순수 실행 시간을 분리합니다. 30장의 5.33 µs는 모델상의 시간입니다. 장비 처리율은 실행된 설계 클록 수를 호스트 경과 초로 나눠 별도로 보고합니다.

## 31.4 첫 실패를 좁히는 순서

| 관측 | 먼저 조사할 경계 | 다음 실행에서 확보할 증거 |
|---|---|---|
| `bursts=0` | 시작, 리셋, 요청 수락 | 두 리셋 해제와 최초 AR |
| AR은 진행하나 `seen=0` | 첫 R, 선두 선택, FIFO 빈 표시 | R 수락과 첫 쓰기 포인터 변화 |
| `failed=1` | `first_bad`의 주소 계산 | 예상 주소부터 R, 저장, FIFO, 출력 순으로 추적 |
| 완료 후 서명만 다름 | 보고 형식, 이전 실행 혼입, 체크섬 | 한 실행 폴더의 입력·로그·버전 일치 |
| 감시 한도 초과 | 두 클록의 진행과 대기 원인 | 마지막 진행 카운터와 정지된 양쪽 신호 |

설계 시각과 호스트 시간을 각각 제한하십시오. 클록 자체가 멈추면 `repeat(50000) @(posedge clk)`도 끝나지 않습니다. 배치 시스템의 벽시계 제한과 취소 후 장비 정리 절차를 준비합니다. 이 책에서 실제 확인한 것은 Icarus 실행과 Yosys 구조 검사입니다. 나머지는 각 도구와 실제 장비에서 새 로그를 얻어야 완료됩니다.
