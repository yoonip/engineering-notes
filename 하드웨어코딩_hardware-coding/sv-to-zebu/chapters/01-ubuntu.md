# 01. Ubuntu에서 컴파일하고 파형을 여는 첫 실습

목표는 회로 파일을 실행 파일로 변환하고, 출력이 정상인지 읽고, 나중에 같은 조건으로 재현하는 것입니다. 새 실습 폴더에는 Makefile이 있습니다. 아래의 설치 절차는 관리 권한이 있는 개인 Ubuntu 환경에서 사용합니다. 공용 개발 서버에서는 관리자가 제공하는 도구 설정을 사용합니다.

## 1. 셸과 현재 위치부터 확인하기

터미널은 글자로 프로그램과 대화하는 창입니다. 셸은 그 글자를 해석합니다. Bash와 csh의 변수 문법이 다릅니다. 이 장은 Bash를 사용합니다. 이 책의 셸 명령은 특별한 표기가 없으면 Bash 기준입니다. 환경 스크립트의 셸을 확인하세요.

```bash
pwd
ps -p $$ -o comm=
cat /etc/os-release
uname -m
ls -la
```

`pwd`는 현재 디렉터리를 출력합니다. `ps`에서 `$$`는 지금 명령을 읽는 셸의 프로세스 번호입니다. `ls -la`의 첫 글자가 d이면 폴더이며 x는 파일의 실행 권한 또는 디렉터리의 통과 권한입니다. `.`는 현재 위치, `..`는 상위 위치, `~`는 개인 홈입니다. 공백이 있는 경로는 큰따옴표로 감쌉니다.

```bash
sudo apt update
sudo apt install git make gcc python3 iverilog
# 그래픽 화면을 사용할 수 있을 때
sudo apt install gtkwave
command -v iverilog vvp python3 make gcc
iverilog -V
vvp -V
```

[Ubuntu 24.04의 Icarus 패키지](https://packages.ubuntu.com/noble/iverilog)는 universe에 있습니다. 패키지가 보이지 않으면 배포판과 저장소 설정을 확인합니다. 이 패키지는 작은 RTL 실습에 사용하며 UVM·상용 에뮬레이터의 대체 기능을 제공한다고 가정하지 않습니다.

## 2. 작업본 준비

아래에서 필요한 방법 하나만 선택합니다. GitHub에서 받는 경우 기존 작업물이 없는 새 경로에 복제합니다. 저장소의 다른 주제까지 모두 내려받을 필요가 없도록 일부 폴더만 선택합니다.

```bash
mkdir -p "$HOME/rtl-study"
cd "$HOME/rtl-study"
git clone --depth=1 --filter=blob:none --sparse https://github.com/yoonip/engineering-notes.git notes
cd notes
git sparse-checkout set '하드웨어코딩_hardware-coding/sv-to-zebu'
cd '하드웨어코딩_hardware-coding/sv-to-zebu'
pwd
test -f Makefile && test -f labs/intro/tick.sv && echo READY
```

내려받은 `sv-to-zebu` 폴더를 직접 Ubuntu에 복사했다면 해당 폴더에서 시작합니다. 상용 도구는 경로의 공백이나 비ASCII 문자에 제약이 있을 수 있습니다. 상용 실습에서는 아래처럼 짧은 ASCII 경로에 새로운 작업본을 만듭니다. 이후 Bash 세션에서 `$WORK` 값을 확인하고 필요하면 다시 설정합니다.

```bash
WORK=$(mktemp -d "$HOME/svbook.XXXXXX") &&
  printf '%s\n' "$WORK" &&
  cp -R . "$WORK/" && cd "$WORK" &&
  ls labs && make help
```

`mktemp -d`가 성공해 새 경로가 출력되는지 확인하세요. 실패하면 다음 명령으로 넘어가지 않습니다. 저장소에서 복사한 하위 폴더 자체는 독립적인 Git 저장소가 아닐 수 있습니다. 변경 이력을 남기려면 원래 복제본에서 작업하거나 개인 작업본에 별도 이력을 시작합니다.

## 3. 명령을 나눠 실행하기

```bash
mkdir -p build
iverilog -g2012 -Wall -s tb_tick -o build/tick.vvp \
  labs/intro/tick.sv labs/intro/tb_tick.sv
vvp build/tick.vvp +VCD
```

| 부분 | 의미 | 생략하거나 틀렸을 때 |
|---|---|---|
| iverilog | 파일 해석과 인스턴스 연결을 수행하고 시뮬레이션 모델을 생성합니다. | 소스 파일 자체에 실행 권한을 줘도 이 단계가 생기지 않습니다. |
| -g2012 | SystemVerilog 2012 문법 모드를 선택합니다. | logic이나 always_ff를 해석하지 못할 수 있습니다. |
| -s tb_tick | 시작할 모듈 이름을 하나로 정합니다. | 설계만 선택하면 클록과 검사가 구동되지 않습니다. |
| -o build/tick.vvp | 생성 파일의 위치입니다. | 상위 build가 없으면 쓰기에 실패합니다. |
| vvp | 앞에서 만든 모델을 실행합니다. | 이전 빌드를 실행하지 않도록 컴파일 성공 여부를 봅니다. |
| +VCD | 테스트벤치가 확인하는 실행 시 인자입니다. | 이 예제에서는 빠지면 새 파형을 쓰지 않습니다. |

실제 흐름은 [Icarus의 컴파일과 실행 예제](https://steveicarus.github.io/iverilog/usage/getting_started.html)와 대조할 수 있습니다. `make -n intro`는 실행할 줄을 먼저 표시합니다. `make intro`는 위 두 단계를 수행합니다. `make smoke`는 입문 회로와 고의 오류 검출 시험, 데이터 모델, APB, AXI, C 모델을 한 차례씩 실행합니다.

## 4. 종료 코드와 로그를 같이 보관하기

```bash
mkdir -p build
set -o pipefail
make smoke 2>&1 | tee build/first.txt
rc=$?
printf 'exit=%s\n' "$rc"
grep -E '^(PASS|FAIL|FATAL)' build/first.txt
```

`2>&1`은 오류 출력을 일반 출력으로 합칩니다. `tee`는 파일과 화면 양쪽에 씁니다. 파이프 마지막 프로그램만 성공하고 앞에서 실패하는 일을 구분하기 위해 Bash에서 `pipefail`을 켭니다. `$?`는 직전 명령의 상태라 다른 명령보다 먼저 복사합니다. 같은 파일명을 재사용하면 이전 기록이 바뀝니다. 반복 실험에는 13장의 별도 기록 도구를 사용하세요.

## 5. GTKWave로 원인 찾기

```bash
make intro
gtkwave build/tick.vcd
```

1. 왼쪽에서 tb_tick, dut 순으로 펼칩니다. clk, rst_n, en, count, pulse를 추가합니다.
2. 전체 구간이 보이도록 맞추고 count 표시를 unsigned decimal로 바꿉니다. 3에서 0으로 바뀌는 지점을 찾습니다.
3. 55 ns와 65 ns의 상승 에지에 커서를 놓습니다. 첫 에지에서는 en이 0이라 값을 유지하고, 다음 에지에서는 펄스와 함께 0이 됩니다. 로그는 이보다 1 ns 늦게 확인합니다.
4. `PERIOD=3`으로 바꿔 파형을 다시 저장하기 전에 원본 VCD를 다른 이름으로 복사합니다. 같은 자극에서 최초 펄스가 앞당겨지는지 비교합니다.

그래픽 환경이 없으면 터미널의 check 번호와 출력값부터 비교합니다. VCD는 변수 정의와 시각별 값 변화를 기록합니다. `head -40 build/tick.vcd`에서 단위와 신호 이름을 확인하세요. 로그의 1 ns와 파일의 1 ps 눈금을 혼동하면 1,000배의 오차가 납니다.

## 6. 오류를 재현하고 첫 원인을 고치기

| 증상 | 확인 명령과 판단 |
|---|---|
| No rule to make target | `pwd`와 `ls Makefile`로 현재 폴더를 확인합니다. |
| Unknown module | `grep -n '^module' labs/intro/*.sv`로 선언과 인스턴스 이름을 대조합니다. |
| 로그가 없거나 오래된 파형 | `ls -lt build`에서 갱신 시각을 보고 컴파일 실패와 +VCD 누락을 구분합니다. |
| 실행 파일에 ^M 표시 | `file 파일명`으로 줄바꿈을 확인합니다. 원본은 보존하고 개인 복사본만 LF로 변환합니다. |
| 프로그램이 끝나지 않음 | 클록이 뛰는지, 리셋이 풀리는지, 완료 대기가 끝나는지 순서대로 확인합니다. |

Vim에서는 `i`로 입력, Esc로 복귀, `:wq`로 저장하고 종료하는 동작을 연습하세요. `/pulse`로 검색하고 `n`으로 다음 위치에 갑니다. 변경하지 않고 나가려면 Esc를 누른 뒤 `:q!`를 입력합니다.

### 확인 문제와 답

컴파일 실패 뒤에도 이전에 생성했던 모델이 남아 있습니다. 다음 실행에서 PASS가 찍히면 최신 소스가 통과한 것일까요? 이전 빌드가 실행될 수 있습니다. `iverilog ... && vvp ...`처럼 성공했을 때만 다음 명령을 호출하고 새 출력 경로와 명령을 함께 남겨야 합니다.
