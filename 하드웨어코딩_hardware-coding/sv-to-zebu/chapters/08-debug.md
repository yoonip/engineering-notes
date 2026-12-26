# 08. 실패한 전송 한 건을 파형에서 역추적하기

시뮬레이션이 끝나고 첫 읽기 결과가 다르다는 로그가 남았습니다. 첫 실패 위치는 오류를 관찰한 곳입니다. 실제 원인은 여러 클록 전의 쓰기에서 발생했을 수 있습니다. 같은 문제를 텍스트 로그, VCD, 상용 디버거 세 가지 경로로 추적해 봅니다.

## 8.1 먼저 비교 기준을 고정하기

[APB 테스트벤치](../labs/apb/tb_apb.sv)는 전송을 구동하고 완료 에지에서 예상 응답을 검사합니다. [RTL](../labs/apb/apb_regs.sv)에서 `control`과 `scratch`의 쓰기 조건은 `complete`를 포함합니다. 따라서 SETUP 직후의 ACCESS가 여러 번 반복되어도 상태 갱신은 한 번뿐입니다.

```bash
make apb WAIT_CYCLES=1
run=$(mktemp -d "$PWD/build/debug.XXXXXX")
cp build/apb.vcd "$run/base.vcd"
vvp build/apb.vvp > "$run/base.log" 2>&1
grep -E '^APB #|^PASS' "$run/base.log"
gtkwave "$run/base.vcd"
```

파형 트리에서 `tb_apb`를 열고 버스 신호와 `dut`의 저장 상태를 같은 시간축에 놓습니다. 먼저 `pclk`과 `presetn`을 위에 둡니다. 아래로 PSEL, PENABLE, PREADY, PWRITE, PADDR, PWDATA, PRDATA, PSLVERR, 내부 SCRATCH 순서로 배치합니다. 주소와 데이터는 16진수, `left`는 부호 없는 십진수로 읽으면 편합니다.

| 시각 | 관찰 | 원인을 좁히는 질문 |
|---|---|---|
| 135 ns | 주소 0의 쓰기 SETUP | 주소가 CONTROL을 선택합니까? |
| 145 ns | ACCESS 대기 | 에지 직전 PREADY가 0일 때 저장이 억제됩니까? |
| 155 ns | 주소 0의 쓰기 완료 | 에지 직후 CONTROL이 12345678로 바뀝니까? |
| 165 ns | 주소 4의 쓰기 SETUP | 새 데이터가 CAFEBABE입니까? |
| 175 ns | ACCESS 대기 | 이전 CONTROL 값이 유지됩니까? |
| 185 ns | 주소 4의 쓰기 완료 | SCRATCH가 CAFEBABE로 바뀝니까? |
| 215 ns | 주소 0 읽기 완료 | PRDATA가 CONTROL의 12345678과 같습니까? |

위 시각은 기본 주기와 대기 1을 사용한 예제에 한정됩니다. [파형 연습실](../waveforms.html)을 파일로 저장한 후 브라우저에서 APB 탭을 선택해도 됩니다. 연습실은 각 상승 에지의 전후 표본을 보여 줍니다. 같은 시각 안의 이벤트 순서를 모두 볼 때는 시뮬레이터의 디버거를 사용하세요.

## 8.2 검사를 통과할 것 같은 결함 만들기

사본에서 쓰기 허용 조건을 잘못 변경하면 어떻게 될까요? [4.6절](04-apb.md)에서는 이른 쓰기를 살펴보았습니다. 이번에는 SCRATCH를 선택한 쓰기에서 엉뚱한 저장소를 덮어쓰도록 만듭니다. 아래 절차는 같은 Bash 세션의 `run`을 사용합니다.

```bash
grep -n 'scratch.*pwdata' labs/apb/apb_regs.sv
sed -E 's/scratch([[:space:]]*)<=([[:space:]]*)pwdata/control\1<=\2pwdata/' \
  labs/apb/apb_regs.sv > "$run/wrong.sv"
diff -u labs/apb/apb_regs.sv "$run/wrong.sv"
iverilog -g2012 -Wall -s tb_apb -o "$run/wrong.vvp" \
  "$run/wrong.sv" labs/apb/tb_apb.sv
mkdir -p "$run/build"
(cd "$run" && vvp wrong.vvp +VCD > wrong.log 2>&1)
rc=$?
echo "exit=$rc"
grep -E '^FATAL|^APB #' "$run/wrong.log"
```

`diff`에서 변경이 정확히 한 곳인지 확인합니다. 파일이 다를 때 비교 명령의 상태는 1입니다. 의도한 오류 시뮬레이션도 0이 아닌 값으로 끝납니다. 두 실패의 의미는 서로 다릅니다. 빈 결과, 컴파일 실패와 데이터 불일치를 혼동하지 않도록 로그를 읽습니다.

예상은 주소 4의 쓰기 직후 CONTROL이 바뀌는 것입니다. 다음 검사가 주소 0의 읽기라면 원래 기대한 12345678 대신 CAFEBABE가 보입니다. 검사기가 먼저 가리킨 주소는 0이고 원인 전송의 주소는 4입니다. 두 주소를 번갈아 쓰지 않고 곧바로 자기 주소만 읽으면 이 관계가 드러나기 어렵습니다.

## 8.3 실패에서 원인으로 거슬러 올라가기

1. 최초 실패 로그에서 기대값, 관측값, 시각을 적고 그 직전의 읽기 완료 에지를 찾습니다.
2. `prdata`가 틀렸을 때 내부 `control`은 맞는지 확인합니다. 맞다면 읽기 선택 논리나 관찰 시점이 우선 조사 대상입니다.
3. 내부 값이 이미 틀렸다면 그 값이 처음 바뀐 시각으로 이동합니다. 당시 `paddr`, `pwdata`와 `complete`를 읽습니다.
4. 같은 에지의 SCRATCH를 비교합니다. 새 데이터가 잘못된 저장소로 이동했다면 선별 조건과 대입 대상을 같이 검토합니다.
5. 수정 후 동일한 테스트를 다시 돌리고 `WAIT_CYCLES=0`과 3도 확인합니다. 바뀐 위치의 파형, 고친 코드, 다시 실행한 명령을 한 묶음으로 남깁니다.

동작이 같아 보이는 두 파형도 시간 원점이 다를 수 있습니다. 주기가 다르다면 절대 나노초 대신 리셋 해제 후 몇 번째 완료인지 먼저 맞춥니다. 주소, 방향, 값과 응답을 하나의 행으로 뽑는 방법은 [10장](10-zebu.md)에서 사용합니다.

## 8.4 VCS·Verdi와 커버리지

라이선스가 설정된 환경에서는 다음 명령으로 UVM 예제를 컴파일합니다. [실행기](../labs/uvm/run.sh)의 `-debug_access+all`은 디버그 접근을 위한 옵션입니다. 이 옵션 자체가 파형을 기록하지는 않습니다. `TRACE=1`의 실제 동작은 [apb_link.sv](../labs/uvm/apb_link.sv)의 `apb_fixture` 안에서 `apb.vcd`를 기록하는 `$test$plusargs` 분기에서 확인합니다.

```bash
SEED=17 TRACE=1 make uvm
command -v verdi urg
```

실행기가 출력한 새 `RUN_DIR`로 이동한 후 파일을 확인합니다. URG가 설치되어 있고 해당 실행이 커버리지 DB를 생성한 경우에만 아래 명령을 적용합니다.

```bash
ls -la
find . -maxdepth 2 \( -name '*.vdb' -o -name '*.vcd' -o -name '*.fsdb' \)
test -d simv.vdb && urg -dir simv.vdb -report coverage_report
```

Verdi에서는 같은 빌드의 소스 목록과 실제로 기록한 파형을 엽니다. FSDB를 사용하려면 설치된 릴리스의 파형 덤프 연동과 실제 덤프 호출을 준비해야 합니다. FSDB가 생성된 경우 `verdi -ssf 파일경로.fsdb`처럼 열 수 있습니다. 계층 트리에서 신호를 고르고, 파형의 값을 바꾼 대입문을 찾아 그 시점의 조건을 평가합니다. [Synopsys Verdi](https://www.synopsys.com/verification/debug/verdi.html)

커버리지 보고서에서는 분모를 먼저 읽습니다. 예를 들어 오류 응답을 한 번 받았다고 가정합니다. 읽기와 쓰기, 올바른 주소와 미정의 주소가 각각 적어도 한 번 등장했더라도 네 가지 조합이 모두 등장했다는 보장은 없습니다. 누락된 조합을 한 건 추가하고, 같은 대상과 같은 수집 옵션에서 전후 차이를 비교하세요.

## 8.5 실험 기록

로그 세 줄로 원인과 관측을 연결해 보세요. 첫 줄에는 실패한 읽기, 둘째 줄에는 마지막 정상 상태, 셋째 줄에는 상태를 바꾼 쓰기 조건을 넣습니다. 마지막으로 다른 대기 길이에서도 같은 결함을 잡은 이유를 설명합니다.
