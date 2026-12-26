# 04. APB3로 레지스터 IP를 설계하고 검증하기

하드웨어를 제어하는 프로그램에서 주소 하나에 값을 쓰면 칩 안에서는 언제 어느 비트가 바뀔까요? 이 장에서는 제어 레지스터에 `0x12345678`을 쓰고 다시 읽습니다. 같은 쓰기 요청이 여러 클록 동안 보이더라도 저장은 한 번만 일어나야 합니다. 이 차이를 파형에서 찾는 것이 목표입니다.

- 설계 파일은 [apb_regs.sv](../labs/apb/apb_regs.sv), 자동 검사 코드는 [tb_apb.sv](../labs/apb/tb_apb.sv)입니다.
- 완료 기준은 대기 0·1·3클록의 실행 결과, 한 건의 파형 해설, 결함을 넣어 검사기가 잡은 로그입니다.
- 명령은 `sv-to-zebu` 폴더에서 실행합니다.

## 4.1 코드를 쓰기 전에 주소표 만들기

IP는 다른 시스템에 연결해 재사용할 수 있도록 인터페이스와 동작을 정한 설계 단위입니다. 여기서는 32비트 데이터와 32비트 바이트 주소를 받는 주변장치를 만듭니다. 32비트는 4바이트이므로 첫 워드가 0번 바이트에서 시작하면 다음 워드는 4번에서 시작합니다. 아래 주소는 주변장치 기준의 상대 주소입니다. 시스템 주소를 사용할 때는 상위 주소 디코더와 기준 주소 변환이 필요합니다.

| 주소 | 이름 | 읽기 | 쓰기 | 리셋 직후 |
|---|---|---|---|---|
| `0x00` | CONTROL | 저장값 | 전체 32비트 교체 | 0 |
| `0x04` | SCRATCH | 저장값 | 전체 32비트 교체 | 0 |
| `0x08` | ID | 고정값 | 오류 | `0x53495001` |
| 그 외 | 미정의 | 오류, 데이터 0 | 오류, 상태 유지 | 해당 없음 |

CONTROL은 이후 기능을 연결할 수 있는 보관용 레지스터입니다. 현재는 저장만 합니다. SCRATCH에는 소프트웨어가 시험용 값을 쓸 수 있습니다. ID는 상수로 연결합니다. ID에 대한 쓰기 요청은 완료하되 오류를 알립니다.

주소 `0x02`는 4바이트 경계에 맞지 않습니다. APB 규격은 정렬되지 않은 접근의 결과를 특정하지 않습니다. 이 IP에서는 오류를 반환하고 상태를 바꾸지 않는다고 명시했습니다. 모든 장치에 이 정책을 그대로 적용하면 안 됩니다. [Arm APB 규격 §2.1.1과 §3](https://documentation-service.arm.com/static/63fe2c1356ea36189d4e79f3)

## 4.2 누가 어떤 신호를 구동하는가

요청자는 버스에서 주변장치를 선택하고 읽기 또는 쓰기를 지시합니다. 주변장치는 응답을 만듭니다. 이 예제에서는 테스트벤치가 요청자이며 `apb_regs`가 주변장치입니다.

| 신호 | 구동 주체 | 해석 |
|---|---|---|
| `PCLK`, `PRESETn` | 실습 환경 | 상승 에지에서 전송을 관찰합니다. 리셋은 0에서 활성입니다. |
| `PSEL`, `PENABLE` | 요청자 | 장치를 선택하고 접근 단계로 넘어갑니다. |
| `PADDR`, `PWRITE` | 요청자 | 주소와 방향입니다. 쓰기는 1, 읽기는 0입니다. |
| `PWDATA` | 요청자 | 쓰려는 값이며 대기 중에도 유지합니다. |
| `PREADY` | 주변장치 | 접근 단계에서 1이면 이번 에지에 끝낼 수 있습니다. |
| `PRDATA`, `PSLVERR` | 주변장치 | 완료 에지에서 읽을 데이터와 오류 여부를 전달합니다. |

SETUP은 한 사이클입니다. 다음 사이클에 PENABLE을 높여 ACCESS로 들어갑니다. PREADY가 0이면 주소와 제어, 쓰기 데이터는 그대로 두고 기다립니다. PSEL·PENABLE·PREADY가 모두 1인 상승 에지에 전송이 완료됩니다. 다음 접근이 같은 장치라면 PSEL을 유지할 수 있지만 PENABLE은 내려 새 SETUP을 만듭니다. PREADY는 PENABLE이 낮을 때도 1일 수 있습니다. [Arm APB 규격 §3.1, §3.3, §3.4](https://documentation-service.arm.com/static/63fe2c1356ea36189d4e79f3#page=20)

## 4.3 파형을 그린 뒤 RTL 읽기

![한 사이클 대기를 포함한 APB 전송](../figures/04.svg)

기본값 `WAIT_CYCLES=1`에서 쓰기 직후 읽기를 붙입니다. 표는 각 상승 에지 직전의 값이며, 저장값 열만 해당 에지의 비차단 대입이 반영된 뒤 값입니다. D를 `0x12345678`로 두겠습니다.

| 에지 | 단계 | PSEL | PENABLE | PWRITE | PREADY | left | 에지 후 CONTROL |
|---|---|---|---|---|---|---|---|
| E1 | 쓰기 설정 | 1 | 0 | 1 | 0 | 0 | 0 |
| E2 | 쓰기 대기 | 1 | 1 | 1 | 0 | 1 | 0 |
| E3 | 쓰기 완료 | 1 | 1 | 1 | 1 | 0 | D |
| E4 | 읽기 설정 | 1 | 0 | 0 | 0 | 0 | D |
| E5 | 읽기 대기 | 1 | 1 | 0 | 0 | 1 | D |
| E6 | 읽기 완료 | 1 | 1 | 0 | 1 | 0 | D |

E2의 갱신 시점을 눈여겨보세요. E2 직후 카운터가 0이 되고 조합 논리로 PREADY가 1이 됩니다. E2가 도착할 때는 PREADY가 0이었습니다. 이미 지나간 에지에서 전송이 성립한 것으로 세면 저장이 한 클록 빨라집니다. 두 시점을 구분하려면 파형에서 PREADY의 상승점과 다음 PCLK 상승점을 따로 표시합니다.

설계 18~25행에서 주소 판정과 전송 판정을 분리합니다.

```systemverilog
wire setup    = psel && !penable;
wire access   = psel && penable;
wire writable = (paddr == 0) || (paddr == 4);
wire legal    = writable || (!pwrite && (paddr == 8));

assign pready  = presetn && access && (left == 0);
wire complete  = access && pready;
assign pslverr = complete && !legal;
```

`writable`은 저장해도 되는 주소인지, `legal`은 현재 방향까지 고려해 허용되는 요청인지 나타냅니다. 오류의 경우에도 `complete`가 생겨야 요청자가 기다림을 끝냅니다. 주소 하위 몇 비트만 비교하면 `0x10000004`가 `0x04`와 같은 레지스터로 잘못 연결될 수 있습니다. 이 예제는 입력 주소 전체를 비교합니다.

28~38행의 조합 블록은 PRDATA를 먼저 0으로 두고 유효한 읽기에서만 바꿉니다. 읽기와 쓰기를 같은 저장소에 연결할 수 있는 이유는 읽기 경로는 현재 값을 고르고 쓰기 경로만 상태를 바꾸기 때문입니다. 40~55행의 순차 블록에서 다음 구간을 찾습니다.

```systemverilog
if (setup)
    left <= WAIT_CYCLES[CW-1:0];
else if (access && left != 0)
    left <= left - 1'b1;

if (complete && pwrite && writable) begin
    if (paddr == 0) control <= pwdata;
    else            scratch <= pwdata;
end
```

카운터가 0~3을 표현하려면 2비트가 필요합니다. 폭 `CW`를 정할 때 가능한 값의 수인 `WAIT_CYCLES+1`을 사용하고 대기 0에도 최소 1비트를 줍니다. 매 ACCESS마다 쓰면 일반 레지스터에서는 마지막 값이 같아 실수를 발견하기 어렵습니다. 나중에 쓰기마다 카운터를 올리거나 FIFO에 넣는 기능을 붙이면 중복 처리가 발생합니다.

## 4.4 검사 순서와 실행 결과

```bash
make apb
mkdir -p build
for w in 0 1 3; do
  iverilog -g2012 -Wall -s tb_apb -Ptb_apb.WAIT_CYCLES=$w \
    -o build/apb_w$w.vvp labs/apb/apb_regs.sv labs/apb/tb_apb.sv || exit 1
  vvp build/apb_w$w.vvp || exit 1
done
vvp build/apb_w1.vvp +VCD
```

`build/apb.vcd`에 파형이 생깁니다. 그래픽 환경에서 `gtkwave build/apb.vcd`로 열고 `tb_apb.dut`의 pclk, psel, penable, pwrite, paddr, pwdata, left, pready, control, prdata, pslverr를 추가합니다. 테스트 4번이 첫 쓰기입니다. 앞의 표는 쓰기와 읽기를 바로 붙인 개념 예시이고, 자동 검사에서는 4번과 첫 CONTROL 재읽기인 6번 사이에 SCRATCH 쓰기 한 건이 더 있습니다.

| 대기 설정 | 각 전송의 클록 수 | 전체 대기 합 | 정상 판정 문구 |
|---|---|---|---|
| 0 | 2 | 0 | `PASS APB transfers=16 expected_errors=5 wait_cycles=0` |
| 1 | 3 | 16 | `PASS APB transfers=16 expected_errors=5 wait_cycles=16` |
| 3 | 5 | 48 | `PASS APB transfers=16 expected_errors=5 wait_cycles=48` |

테스트벤치 22~56행의 `transfer`는 하강 에지에 입력을 바꾸고 상승 에지에서 응답을 읽습니다. `!==`로 알 수 없는 값도 잡습니다. 쓰기 전 내부 레지스터 두 개를 기억해 완료 직전까지 유지되는지도 확인합니다. 이 검사는 설계 내부 이름에 의존합니다. 이후 UVM의 버스 모니터는 외부 신호만으로 완료된 전송을 재구성합니다.

1. 1~3번은 리셋값과 ID를 확인합니다. 4~6번은 두 주소가 독립적으로 저장되는지 확인합니다.
2. 7~12번은 ID 쓰기 금지, ID 유지, 비정렬 읽기·쓰기, 상위 주소가 다른 쓰기, 미정의 읽기를 검사합니다. 8번의 ID 재읽기만 정상입니다.
3. 13~14번은 잘못된 쓰기가 정상 데이터를 손상하지 않았는지 확인합니다. 15~16번은 다시 리셋해 저장값이 지워졌는지 확인합니다.

## 4.5 정상 전송이 잘못된 회로를 통과하는 세 가지 경우

| 잘못된 구현 | 통과해 버리는 시험 | 문제를 드러내는 입력 |
|---|---|---|
| 주소 비트 2만 사용해 상위 주소를 버립니다. | 오프셋 0과 4만 쓰고 읽습니다. | 상위 비트가 다른 주소에 쓰고 원래 4번 주소의 보존을 확인합니다. |
| ACCESS에 들어오자마자 씁니다. | 대기가 0인 전송만 실행합니다. | 대기 3을 주고 각 대기 에지의 내부 상태를 비교합니다. |
| 완료 후에 읽기 값을 가져옵니다. | 정상값이 0인 위치만 읽습니다. | ID의 고정값을 실제 완료 시점에 표본화하고 다음 에지 값과 대조합니다. |

마지막 사례에서는 설계보다 먼저 관찰자를 의심해야 합니다. 실제 데이터가 유효한 구간을 떠나서 찍은 값은 기준 데이터로 쓸 수 없습니다.

다음 단언은 완료 직후 다시 완료하는 경우를 찾습니다. `|=>` 오른쪽 식은 다음 표본화 에지에서 검사합니다. SVA를 지원하는 시뮬레이터에서 사용하세요.

```systemverilog
assert property (@(posedge pclk) disable iff (!presetn)
    (psel && penable && pready) |=> !(psel && penable && pready));
```

이 한 규칙만으로 전체 APB 순서를 보장하지는 못합니다. 다음 에지에 PENABLE이 계속 1이지만 PREADY가 0인 잘못된 상황도 추가로 검사할 필요가 있습니다.

## 4.6 결함을 넣어 검사기의 역할 증명하기

아래 명령은 생성물 디렉터리에 새 사본을 만듭니다. 완료 조건을 접근 조건으로 느슨하게 바꾸고 대기 중 조기 쓰기를 유도합니다.

```bash
mkdir -p build
sed 's/complete && pwrite && writable/access \&\& pwrite \&\& writable/' \
  labs/apb/apb_regs.sv > build/apb_early.sv
iverilog -g2012 -s tb_apb -o build/apb_early.vvp \
  build/apb_early.sv labs/apb/tb_apb.sv
vvp build/apb_early.vvp
```

기본 대기에서는 첫 쓰기에서 `APB state changed before completion`으로 실패해야 합니다. 대기를 0으로 바꾸면 결함이 드러나지 않는 이유를 E2와 E3의 차이로 설명해 보세요. 실험 기록에는 정상 로그, 결함 검출 로그, 대기 중의 상태를 표시한 파형과 원인을 한 문장으로 적습니다. 단순 값 비교가 놓친 시간 조건을 설명할 수 있어야 다음 장의 응답 지연 검사도 이해할 수 있습니다.
