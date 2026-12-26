# 46. 무료 도구로 RTL과 UVM을 어디까지 실행할 수 있을까요

명령어가 실행됐다는 것, 회로가 시간에 따라 동작했다는 것, 요구사항을 모두 만족한다는 것은 각기 다른 주장입니다. 검증 보고서를 받을 때는 어떤 소스가 어떤 도구에서 실제로 실행됐고 어떤 실패를 검출했는지를 물어보십시오.

## 46.1 준비 비용과 검증 범위

| 접근법 | 사용자 PC에 필요한 것 | 직접 할 수 있는 일 | 빠져 있는 일 |
|---|---|---|---|
| PDF와 소스 해설 | 문서 뷰어 | 예상 동작과 코드 검토 | 회로 실행 |
| 단독 실행 HTML | 압축 해제를 지원하는 최신 브라우저 | 포함된 합성 회로에 클록과 리셋을 넣어 부팅 | 편집한 SV 재컴파일, UVM, X/Z |
| Icarus + vvp | 무료 컴파일러와 실행기 | RTL, 독립 시험기, VCD와 오류 주입 | 이 프로젝트의 전체 클래스 기반 UVM |
| pyslang | 언어 프런트엔드와 UVM 소스 | 구문, 타입, 계층, 포트 연결 점검 | 시간의 경과와 실제 전송 |
| Verilator + C++ + UVM | 호환 버전과 빌드 도구 | 통합 SoC와 객체 기반 UVM 동적 실행 | 모든 상용 기능과 동일한 동작 보장 |
| Yosys | 합성 도구 | 메모리·제어 논리 구조 검사, 실행판 생성 | 공정 코너별 실물 타이밍 |
| VCS와 ZeBu | 지원 설치본, 라이선스, 프로젝트, 장비 | 현장 교차 검증과 에뮬레이션 | 이 프로젝트에서는 실제 구동 결과 미확보 |

[Icarus Verilog](https://github.com/steveicarus/iverilog)와 [Verilator](https://verilator.org/guide/latest/copyright.html)는 공개 소프트웨어입니다. [Accellera UVM](https://www.accellera.org/downloads/standards/uvm)은 검증 클래스와 매크로를 제공하는 라이브러리입니다. UVM을 내려받기만 해서는 시간을 진행시킬 시뮬레이터가 생기지 않습니다.

## 46.2 새 Ubuntu 환경에서 시작합니다

다음은 Ubuntu용 재현 절차입니다. 실측 플랫폼은 Windows의 UCRT64와 MSYS Bash였습니다. 배포판 패키지 버전은 환경마다 다르므로 실제 선택된 실행 파일의 버전을 기록하십시오. Linux에서도 부모 디렉터리가 있어야 기존 IP의 상대 경로를 찾습니다.

```bash
sudo apt update
sudo apt install git build-essential python3 iverilog gtkwave
git clone --depth=1 https://github.com/yoonip/engineering-notes.git
cd engineering-notes/하드웨어코딩_hardware-coding/sv-to-zebu/soc
iverilog -V
make boot
make open
gtkwave build/soc.vcd
```

`make boot`는 주소 분할과 FIFO를 포함한 설계 파일을 모으고 `iverilog -g2012 -s tb_soc`로 컴파일합니다. 그 다음 `vvp`가 시간 이벤트를 처리하고 Python이 완료 기록을 대조합니다. `make open`은 CPU와 주변장치 단독 회귀, 절전과 재시작, 네 클록 조건, 보드용 자가시험과 두 시스템 모델을 더 실행합니다. 시뮬레이터가 없으면 이 단계는 실행되지 않습니다.

도구가 없을 때 로그의 첫 번째 실패를 읽으십시오. `command not found`는 환경 오류, 모듈 부재는 목록 또는 추출 오류, `BOOT_CHECK`는 호스트의 기능 판정 실패입니다. 이 세 가지를 똑같은 회로 결함으로 세면 안 됩니다.

## 46.3 UVM을 공개 시뮬레이터에서 동적으로 실행합니다

[Verilator 변경 이력](https://verilator.org/guide/latest/changes.html)에서 UVM 2020-3.2 지원은 5.052에 명시됐습니다. [지원 범위와 제한](https://github.com/verilator/verilator/issues/1538)을 확인하십시오. 여기서는 5.054와 Accellera 2020.3.2로 확인했습니다. OS 기본 설치본이 같은 기능을 갖춘다고 가정하지 않습니다. [설치 안내](https://verilator.org/guide/latest/install.html)에서 대상 버전에 맞는 빌드를 준비합니다.

```bash
verilator --version
g++ --version
# 내려받은 1800.2-2020.3.2 안의 src 폴더를 지정합니다.
export UVM_SRC="$HOME/eda/1800.2-2020.3.2/src"
test -s "$UVM_SRC/uvm_pkg.sv"
make verilate UVM_ARGS="--jobs 4"
```

[실행기](../tools/run_uvm.py)는 실행마다 새 폴더를 만들고 `build/design.f`의 28개 입력과 `dv/soc_uvm.sv`를 복사합니다. `sources.json`으로 원본과 짧은 파일명을 연결합니다. `--cc --exe --main`은 C++ 실행 모델과 기본 진입점을 만들고 `--timing`은 클록·지연 이벤트를 처리합니다. `--output-groups 24`는 생성 파일을 묶어 C++ 컴파일 부담을 조절합니다. `-O0`은 컴파일 대기 시간을 줄이는 선택입니다. 벤치마크용 최적화 설정과 구분합니다.

컴파일 경고를 오류로 승격하지 않으며 시간 단위와 폭 관련 일부 경고를 억제합니다. 이 설정으로 정적 진단이 깨끗하다고 결론 내릴 수 없습니다. `UVM_NO_DPI`는 C 기반 DPI 의존성을 줄이는 대신 이름 제약 검사도 약화합니다. 실제 실행에서 DPI 사용 권고와 컴포넌트 이름 확인 생략 경고가 각각 한 건 있었습니다. 이 경고를 삭제하지 않고 [기준 로그](../results/normal.txt)에 보존했습니다.

## 46.4 성공과 실패가 함께 찍힐 때

```text
SOC_UVM_PASS checked=39 rejected=6 waited=25 goals=ff
UVM_WARNING : 2
UVM_ERROR   : 0
UVM_FATAL   : 0
```

정상 실행에는 위 성공 요약이 정확히 한 번 있어야 합니다. `waited`는 한 번 이상 기다린 접근 수입니다. 총 39건 중 6건은 잘못된 접근을 의도했고 실제로 거절됐습니다. `ff`는 미리 지정한 관찰 항목 8개를 모두 봤다는 의미입니다. 기능 커버리지 전체나 라인 커버리지 100%라는 뜻은 아닙니다.

결함 실행에서는 성공 문구가 없어야 하고 지정한 치명적 보고가 한 번 있어야 합니다. `+MUTATE_DATA`는 읽은 ID를 바꾸고 `+MUTATE_ERROR`는 주소 오류 표시를 바꾸며 `+MUTATE_DROP`은 마지막 관측을 지웁니다. 모두 이 환경에서는 프로세스 종료 코드가 0이었습니다. 셸의 성공 여부만 사용하면 세 실패를 모두 놓칩니다. 실행기는 보고 요약의 개수, 실제 치명적 보고 ID, 타임아웃, 성공 표식까지 확인합니다.

## 46.5 다시 실행할 때 선택할 경로

미리 컴파일한 실행 파일은 현재 소스와 해시가 맞을 때만 같은 설계의 검증에 사용할 수 있습니다. 코어의 비교 상수 하나라도 고치면 `make verilate`를 다시 실행하십시오. Windows에서는 `--work D:/soc-work`처럼 공백이 없는 영문 빌드 경로를 선택합니다. 장치 설정, 라이선스와 개인 경로는 개인 기록에만 남깁니다.

상용 도구가 있는 곳에서는 `make uvm`과 `make uvm-negative`로 VCS의 UVM 1.2 경로를 교차 확인합니다. UVM 1.2와 2020.3.2 모두 정적 검사에서 오류가 없었지만, 실제로 실행한 라이브러리는 2020.3.2입니다. [47장](47-zebu.md)의 에뮬레이터 대상에는 동적 클래스와 파일 입출력을 넣지 않습니다.
