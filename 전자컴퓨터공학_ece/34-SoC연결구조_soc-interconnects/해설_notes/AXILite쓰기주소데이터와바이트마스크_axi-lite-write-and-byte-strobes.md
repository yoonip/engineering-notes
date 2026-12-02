# AXI4-Lite 쓰기 주소·데이터와 바이트 마스크 | AXI4-Lite Write Channels and Byte Strobes

[SoC 연결 구조 목차](../README.md) · [준비된 순간에만 옮기기](준비된순간에만옮기기_ready-valid-backpressure.md) · [크레딧과 흐름 제어](크레딧으로흐름제어_credit-flow.md)

CPU가 주변장치의 제어 레지스터에 값을 쓰는 명령은 하나입니다. 그러나 AXI4-Lite 인터페이스에서는 주소와 데이터가 다른 채널로 이동하므로 도착 순서가 달라질 수 있습니다. 수신 회로는 받아 둔 주소에 받아 둔 데이터를 한 번 적용하고, 결과를 보낼 때까지 보존해야 합니다. 여기서는 그 과정을 살펴보기 위해 한 번에 쓰기 한 건을 처리하는 32비트 레지스터를 사용합니다.

## 쓰기 한 건을 이루는 세 채널

| 채널 | 이동하는 정보 | 수락되는 에지 |
| --- | --- | --- |
| `AW`(Write Address) | 주소 `AWADDR`와 실제 인터페이스에서 필요한 주소 속성 | `AWVALID && AWREADY`인 `ACLK` 상승 에지 |
| `W`(Write Data) | 데이터 `WDATA`와 바이트별 유효 표시 `WSTRB` | `WVALID && WREADY`인 `ACLK` 상승 에지 |
| `B`(Write Response) | 정상 또는 오류 응답 `BRESP` | `BVALID && BREADY`인 `ACLK` 상승 에지 |

`AW`와 `W`는 같은 에지에서 수락될 수도 있고, 데이터가 주소보다 먼저 수락될 수도 있습니다. 쓰기 시작 쪽은 상대가 `AWREADY`, `WREADY`를 올릴 때까지 기다렸다가 `VALID`를 올리는 식으로 설계하지 않습니다. 한 채널에서 `VALID`를 올린 뒤 그 채널의 전송이 이루어질 때까지 데이터·주소·마스크를 고정합니다. 수신 회로는 주소와 데이터를 모두 수락한 뒤 `BVALID`를 올립니다. 응답을 만들어 두고도 `BREADY`가 먼저 올라오기만 기다리면, `BVALID`를 기다리는 요청 쪽과 서로 멈출 수 있습니다. [Arm IHI 0022H §A3.2 채널 전송](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=41) · [§A3.3.1·그림 A3-7 AXI4 응답 조건](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=46)

AXI4-Lite의 데이터 버스 폭은 32비트나 64비트로 고정됩니다. 한 거래에서 데이터를 한 번 전송하므로 전체 AXI4의 `WLAST`를 별도 신호로 두지 않습니다. 여러 건을 진행 중 상태로 둘 수 있지만, 수신 회로는 준비 신호로 수락 건수를 제한할 수 있습니다. 실습은 주소와 데이터 각각 한 건을 보관하고, 그 쌍의 응답이 수락될 때까지 새 주소와 데이터를 받지 않습니다. 이를 통해 데이터가 어떤 주소와 짝인지 파형에서 추적하기 쉽습니다. [Arm IHI 0022H §§B1.1.1–B1.1.4 AXI4-Lite 신호와 제한](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=120)

## 먼저 받은 절반을 보관하기

주소만 먼저 수락하면 주소를 복사하고 주소 보관함이 찼다고 표시합니다. 주소 채널의 `READY`를 내리되 데이터 채널은 다음 값을 받을 수 있게 둡니다. 데이터가 먼저 들어온 경우에 대비해 `WDATA`와 `WSTRB`도 함께 별도의 레지스터에 복사합니다. `VALID && READY`가 끝난 채널에서 송신 쪽은 다음 값으로 버스를 바꿀 수 있으므로, 조합식에서 현재 `AWADDR`나 `WDATA`를 다시 읽으면 다른 거래의 정보가 들어갈 수 있습니다.

```mermaid
flowchart LR
    A["AW 수락"] --> AH["주소 저장"]
    W["W 수락"] --> WH["데이터와 바이트 마스크 저장"]
    AH --> J["두 값이 모두 들어오면 주소와 마스크 검사"]
    WH --> J
    J --> C["필요한 바이트만 기록하고 응답 등록"]
    C --> B["B가 수락될 때까지 응답 유지"]
```

두 보관함이 모두 찬 다음 상승 에지에서 회로는 해당 쓰기 한 건을 처리합니다. 이 에지에서 보관함 표시를 비우고, `BRESP`와 `BVALID`를 등록합니다. `BREADY`가 0인 동안에는 기존 `BVALID`, `BRESP`를 유지합니다. 응답 대기가 여러 사이클이어도 레지스터 기록은 반복되지 않습니다. 실습의 `write_commit`은 지원 주소에서 하나 이상의 바이트 쓰기를 실행한 에지만 기록합니다. 같은 값을 다시 써서 비트 값이 우연히 유지되는 경우도 이 신호로 한 번의 쓰기를 확인할 수 있습니다.

| 첫 시나리오의 시간 | 파형에서 확인한 동작 |
| ---: | --- |
| 35 ns | 주소를 수락합니다. 데이터와 응답은 아직 없습니다. |
| 75 ns | 데이터와 마스크를 수락합니다. |
| 85 ns | 선택된 바이트를 기록하고 `BVALID=1`, `BRESP=00`을 등록합니다. |
| 135 ns | 요청 쪽이 응답을 수락합니다. 85 ns 이후의 대기 구간에는 추가 기록이 없습니다. |

`dut.aw_full`, `dut.w_full`, `write_commit`과 `BVALID/BREADY`를 같은 시간축에서 보면 수락, 기록, 응답 수락을 각각 찾을 수 있습니다. 이 시각은 실습의 10 ns 클록과 시험 입력에서 얻은 값입니다. AXI4-Lite로 특정 응답 지연 시간이 정해지는 것은 아닙니다.

## 바이트별 쓰기와 응답의 의미

`WSTRB[n]`은 `WDATA[8n+7:8n]`에 해당하는 8비트의 유효 표시입니다. 예제에서 `0101`을 쓰면 네 바이트 중 0번과 2번만 기록합니다. `n=0`은 이 32비트 데이터 버스의 하위 비트 구간입니다. 소프트웨어의 바이트 주소와 어떤 버스 구간을 연결할지는 인터페이스 및 시스템의 바이트 배치를 대조합니다. [Arm IHI 0022H §A3.4.4 Write strobes](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=54)

| 바이트 위치 | 3 | 2 | 1 | 0 |
| --- | --- | --- | --- | --- |
| 기존 `0x11223344` | `11` | `22` | `33` | `44` |
| 들어온 `0xAABBCCDD` | `AA` | `BB` | `CC` | `DD` |
| `WSTRB=0101` | 0 | 1 | 0 | 1 |
| 기록 뒤 `0x11BB33DD` | `11` | `BB` | `33` | `DD` |

실습의 오프셋 `0x00`은 `WSTRB=0000`인 쓰기를 받으면 바이트를 변경하지 않고 `OKAY(00)` 응답을 한 번 보냅니다. 지원하지 않는 오프셋은 마스크를 검사하기 전에 `SLVERR(10)`로 처리합니다. AXI4-Lite의 바이트 마스크 지원 범위는 대상에 따라 다릅니다. Arm 규격은 메모리 접근 대상에는 마스크를 온전히 지원하도록 요구하며, 다른 대상은 지원하지 않는 조합을 오류로 보고하거나 마스크를 무시하는 경우도 허용합니다. 전체 AXI를 AXI4-Lite로 변환할 때도 모든 스트로브가 0인 거래가 수신기에 올 수 있습니다. 따라서 실제 장치의 레지스터 문서에서 바이트 접근, 0 마스크, 정렬되지 않은 주소의 동작을 확인합니다. [Arm IHI 0022H §B1.1.3 바이트 스트로브](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=121)

`SLVERR`는 이미 대상까지 온 접근에서 대상이 오류를 알리는 응답입니다. 인터커넥트가 주소에 대응하는 대상을 찾지 못한 경우의 `DECERR(11)`와 구분합니다. 실습은 단일 대상으로 들어온 `0x04`와 `0x02`의 접근을 거절합니다. `0x02`에 대한 결과는 이 레지스터의 지원 범위를 보여 줍니다. 다른 AXI4-Lite 대상의 허용 주소나 오류 응답까지 정하는 사례는 아닙니다. [Arm IHI 0022H §A3.4.5, 표 A3-5 응답 코드](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=59)

```systemverilog
if (strobe_hold[lane]) // 수락한 WSTRB에서 이 바이트를 기록하도록 표시했는지 검사합니다.
    reg_value[lane*8 +: 8] <= data_hold[lane*8 +: 8]; // +: 8은 시작 비트부터 폭 8비트를 선택하고, <=는 클록 갱신에 사용합니다.
```

## 리셋과 시험 범위

실습에서는 `ARESETn`을 0으로 내리면 비동기적으로 두 보관함과 `BVALID`를 비우고 레지스터를 `0x11223344`로 초기화합니다. 리셋 해제는 테스트벤치가 `ACLK` 상승 에지에 맞춥니다. 리셋 직전 주소만 받은 시험에서는 초기화 뒤 새로운 쓰기의 데이터를 받아도 예전 주소와 연결되지 않습니다. 이어서 새 주소가 들어온 뒤에만 응답합니다. 시스템이 독립 리셋을 쓴다면 어느 블록과 거래를 함께 초기화할지, 보류 중 요청을 어떻게 마무리하거나 폐기할지 인터커넥트 규약으로 정합니다. [Arm IHI 0022H §A3.1.2 리셋](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=40)

[실습 RTL](../../../예제_examples/공학기초_foundations/axi-lite-write/axi_lite_write.sv)은 쓰기 세 채널, 하나의 32비트 레지스터, 수락된 순서대로 한 건씩 처리하는 범위를 다룹니다. 읽기 채널이나 `AWPROT`를 처리하지 않으며, `reg_value`와 `write_commit`은 테스트에서 관찰하기 위한 신호입니다. [자체 판정 테스트벤치](../../../예제_examples/공학기초_foundations/axi-lite-write/tb_axi_lite_write.sv)는 아래처럼 독립적으로 계산한 레지스터 값과 응답, 수락 횟수를 대조합니다. 실제 칩이나 보드를 연결하지 않고 Icarus Verilog 13.0에서 확인했습니다.

| 조건 | 예상 및 실행 결과 |
| --- | --- |
| 주소 먼저, `0101`, 응답 대기 | `0x11BB33DD`, `OKAY`, 기록 1회 |
| 데이터 먼저, `1010` | `0xDEBBBEDD`, `OKAY`, 기록 1회 |
| 동시에 수락, `0000`, 지원 주소 | `0xDEBBBEDD` 유지, `OKAY`, 기록 없음 |
| 지원하지 않는 오프셋 `0x04` | 값 유지, `SLVERR`, 기록 없음 |
| 지원하지 않는 오프셋 `0x02`, `0000` | 값 유지, `SLVERR`, 기록 없음 |
| 주소만 수락한 상태에서 리셋, 이후 새 쌍 | 이전 주소 폐기, `0xCAFEF00D`, `OKAY`, 새 기록 1회 |

주소를 보관한 뒤 입력선을 바꾸는 실험은 미수락 주소를 쓰는 결함을 잡습니다. 마스크를 무시한 복사본, 응답 대기 중 `BVALID`를 한 사이클 뒤 내리는 복사본도 같은 테스트에서 실패를 확인했습니다. 정상 실행의 최종 수락 횟수는 `AW=7`, `W=6`, `B=6`이고 바이트 쓰기 기록은 3회입니다. 리셋 직전에 주소 한 건만 따로 수락한 시점을 남겨 두면 각 집계의 차이가 설명됩니다.

저장소 루트에서 PowerShell로 실행합니다. `iverilog`와 `vvp`가 실행 경로에 있어야 합니다. `+vcd=`로 생성한 파일을 파형 뷰어에서 열 수 있습니다.

```powershell
Push-Location '예제_examples/공학기초_foundations/axi-lite-write'  # 현재 경로를 기억하고 실습 폴더로 이동합니다.
$out = Join-Path ([IO.Path]::GetTempPath()) ('axi-lite-write-' + [guid]::NewGuid())  # 임시 폴더에 고유한 출력 경로를 잡습니다.
iverilog -g2012 -Wall -s tb_axi_lite_write -o "$out.vvp" axi_lite_write.sv tb_axi_lite_write.sv  # -s로 테스트벤치를 최상위 모듈로 지정합니다.
if ($LASTEXITCODE -eq 0) { vvp "$out.vvp" "+vcd=$out.vcd" }  # 컴파일이 성공하면 시뮬레이션을 실행하고 파형을 저장합니다.
Pop-Location  # 앞에서 기억한 경로로 돌아갑니다.
```

## English

AXI4-Lite write address and write data can arrive in either order. Store each accepted transfer, apply the selected byte lanes once, and hold the write response until the requester accepts it. This exercise implements one register and the write channels, with explicit zero-strobe and reset behavior. The self-checking SystemVerilog test covers both arrival orders, response backpressure, partial writes, and a half-transaction cleared by reset.
