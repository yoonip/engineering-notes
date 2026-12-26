# 05. AXI4-Lite IP에서 주소와 데이터를 짝짓기

[4장의 APB 실습](04-apb.md)에서는 주소와 쓰기 데이터가 같은 전송에 속한다는 것을 신호를 보고 바로 알 수 있었습니다. 이번에는 데이터가 먼저 도착하고 주소는 세 클록 뒤에 도착할 수도 있습니다. 먼저 받은 값을 어디에 얼마나 오래 보관할지 정하는 일이 설계의 출발점입니다.

- [axi_lite_regs.sv](../labs/axi/axi_lite_regs.sv)는 CONTROL·SCRATCH·ID를 AXI4-Lite에 연결한 예제입니다.
- [tb_axi.sv](../labs/axi/tb_axi.sv)는 쓰기 주소와 데이터를 다른 시점에 보내고, 응답을 일부러 늦게 받습니다.
- 파형에서 채널별 수락 시점, 레지스터 갱신, 응답 소비가 일어난 에지를 직접 표시해 보세요.

## 5.1 주변장치의 성격에 맞는 인터페이스 고르기

| 인터페이스 | 다루는 단위 | 흔한 용도 | 이 장과의 관계 |
|---|---|---|---|
| APB3 | SETUP과 ACCESS를 거치는 단일 접근 | 단순 제어 레지스터 | 4장의 비교 대상 |
| AXI4-Lite | 주소당 데이터 한 번, 읽기와 쓰기 경로 분리 | CPU의 제어·상태 접근 | 직접 구현 |
| AXI4 | 주소 하나에 여러 데이터 전송을 묶는 버스트 지원 | 메모리와 DMA | 전송 길이·순서·ID 설계가 추가됨 |
| AXI4-Stream | TVALID·TREADY로 주고받는 데이터 흐름 | 영상 픽셀·샘플·패킷 | 메모리 주소 없이 데이터를 전달하며 TLAST로 패킷 경계를 나타낼 수 있음 |

예를 들어 영상 가속기의 가로 길이와 시작 명령은 AXI4-Lite 레지스터에 쓰고, 실제 픽셀은 스트림으로 공급할 수 있습니다. 메모리에 쌓인 영상을 직접 가져오는 DMA라면 메모리 쪽에는 AXI4를 사용할 수 있습니다. 같은 가속기 안에서도 제어와 데이터의 요구 처리량이 다릅니다. [Arm AXI 규격 B1](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=120) · [Arm AXI-Stream 규격 2.6](https://documentation-service.arm.com/static/64819f1516f0f201aa6b963c#page=26)

실습 IP는 32비트 워드를 사용합니다. 동시에 진행할 수 있는 요청은 쓰기 한 건과 읽기 한 건입니다. 같은 주소에 대해 쓰기 갱신과 읽기 주소 수락이 같은 에지에 겹치면 이 IP는 갱신 전 값을 돌려줍니다. 주소별 접근 권한 필터는 구현하지 않아 `awprot`과 `arprot`은 사용하지 않습니다. 이 예제의 검증 범위는 레지스터 동작과 선택한 핸드셰이크 시나리오까지입니다.

## 5.2 한 채널의 규칙을 다섯 곳에 적용하기

핸드셰이크는 VALID와 READY가 모두 1인 ACLK 상승 에지에서 해당 채널의 값을 한 번 넘기는 사건입니다. 송신자는 보낼 수 있으면 VALID를 올립니다. 이때 상대가 READY를 먼저 올리기만 기다리면 교착될 수 있습니다. VALID가 1인데 READY가 0이면 송신자는 VALID와 전송 내용을 다음 에지까지 유지합니다. 수신자가 잠시 받지 못해 전달을 늦추는 상황을 역압 또는 backpressure라고 부릅니다. [Arm AXI 규격 A3.2~A3.3](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=43)

| 채널 | 송신자 → 수신자 | 전달 내용 | 수락 조건 |
|---|---|---|---|
| AW | 요청자 → IP | 쓰기 주소와 속성 | `awvalid && awready` |
| W | 요청자 → IP | 데이터와 유효 바이트 마스크 | `wvalid && wready` |
| B | IP → 요청자 | 쓰기 결과 | `bvalid && bready` |
| AR | 요청자 → IP | 읽기 주소와 속성 | `arvalid && arready` |
| R | IP → 요청자 | 읽은 값과 처리 결과 | `rvalid && rready` |

쓰기 성공 응답 OKAY는 이 예제에서 `2'b00`, 장치가 거절한 접근 SLVERR는 `2'b10`입니다. AW와 W가 각각 수락된 뒤에 B 응답을 냅니다. BREADY가 0이어도 IP가 응답을 준비했다면 BVALID를 올리고 유지해야 합니다. 읽기는 AR을 받은 다음에 R이 나옵니다. 읽기·쓰기가 각각 진행 중일 수 있어 B 하나가 끝났다고 R까지 끝난 것은 아닙니다.

## 5.3 저장 공간부터 정하고 READY를 만들기

![주소와 데이터 도착 시점이 다른 AXI 쓰기](../figures/05.svg)

설계 30~38행의 `addr_q`는 주소를, `data_q`와 `strb_q`는 데이터와 유효 바이트를 보관합니다. `have_addr`와 `have_data`는 각 보관칸에 유효한 정보가 있는지 나타냅니다.

```systemverilog
assign awready = !have_addr && !bvalid;
assign wready  = !have_data && !bvalid;
assign arready = !rvalid;
wire commit = have_addr && have_data && !bvalid;
```

먼저 W를 받으면 `have_data`가 1이 되어 WREADY는 내려가지만 AWREADY는 유지됩니다. 이어 AW를 받으면 다음 에지에 `commit`이 참이 됩니다. 이 에지에서 두 칸을 비우고 BVALID를 올립니다. 쓰기 응답이 남아 있는 동안에는 다음 쓰기를 받지 않습니다. READY가 저장된 상태만 보도록 해 외부 VALID에서 READY까지 직접 이어지는 조합 경로를 피했습니다.

53~83행에서 두 조건을 독립적으로 평가하는 부분입니다. 두 번째 조건을 `else if`로 바꾸면 같은 에지에 AW와 W를 모두 받았다고 외부에 알리고도 한쪽을 잃어버릴 수 있습니다.

```systemverilog
if (awvalid && awready) begin
    addr_q <= awaddr;
    have_addr <= 1;
end
if (wvalid && wready) begin
    data_q <= wdata;
    strb_q <= wstrb;
    have_data <= 1;
end
```

다음 표는 데이터가 먼저 전송되고 주소는 세 에지 뒤에 따라오는 경우의 한 예입니다. E5에 쓸 데이터는 입력 포트가 아니라 E1에 기록한 `data_q`에서 가져옵니다. E5가 지나고 올라간 BVALID는 E6부터 샘플링됩니다.

| 에지 | 상승 에지에 일어난 일 | 에지 후 주소칸 | 에지 후 데이터칸 | 에지 후 BVALID |
|---|---|---|---|---|
| E1 | W 수락 | 비어 있음 | 저장 | 0 |
| E2~E3 | AW 대기 | 비어 있음 | 저장 | 0 |
| E4 | AW 수락 | 저장 | 저장 | 0 |
| E5 | 저장 및 응답 생성 | 비어 있음 | 비어 있음 | 1 |
| E6~E7 | BREADY가 0, 응답 유지 | 비어 있음 | 비어 있음 | 1 |
| E8 | BREADY가 1, 응답 소비 | 비어 있음 | 비어 있음 | 0 |

이 표는 지연을 설명하기 위한 예시입니다. 직접 같은 상황을 만들려면 테스트벤치 146행의 쓰기에서 `aw_gap=3`, `w_gap=0`은 유지하고 `stalls`를 0에서 2로 바꿔 보세요. 처리량을 늘리려면 추가 요청을 저장할 공간, 빈칸 계산과 응답 순서 검사가 더 필요합니다.

## 5.4 WSTRB를 손으로 계산하기

네 바이트를 한 번에 전달해도 유효한 바이트는 다를 수 있습니다. `WSTRB[i]`는 데이터의 `[8*i +: 8]` 범위를 고릅니다. 0번 바이트가 가장 낮은 8비트입니다. 예제의 `merge_bytes`는 이전 값을 먼저 복사한 뒤 선택된 부분만 교체합니다.

```systemverilog
merge_bytes = old_word;
for (lane = 0; lane < 4; lane = lane + 1)
    if (mask[lane])
        merge_bytes[8*lane +: 8] = new_word[8*lane +: 8];
```

테스트벤치가 `0x11223344`를 쓴 다음 `0xAABBCCDD`를 `4'b0101`로 덮어씁니다. 맨 오른쪽부터 마스크 비트를 대응시켜 보세요.

| 바이트 위치 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|
| 기존 값 | 11 | 22 | 33 | 44 |
| 새 값 | AA | BB | CC | DD |
| WSTRB | 0 | 1 | 0 | 1 |
| 저장 결과 | 11 | BB | 33 | DD |

기대값은 `0x11BB33DD`입니다. 유효한 쓰기 주소에서 마스크가 전부 0이면 상태를 유지하고 OKAY로 응답합니다. ID 쓰기와 그 외 미정의 주소는 SLVERR입니다. 이 설계는 비정렬 접근을 지원하지 않기로 정했습니다. [Arm AXI4-Lite의 쓰기 스트로브 처리](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=121)

주소 2의 오류 쓰기에서는 `WSTRB=4'hC`를 냅니다. 32비트 버스에서 주소 2부터 시작하면 첫 데이터의 바이트 0·1은 시작 주소보다 앞에 있습니다. 두 바이트를 비활성화한 상태에서 수신 IP가 비정렬 주소를 거절하고 기존 상태를 보존하는지 확인합니다. [Arm AXI 규격 A3, 비정렬 전송](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=56)

## 5.5 테스트벤치가 대기와 경쟁을 검사하는 방법

```bash
make axi
mkdir -p build
iverilog -g2012 -Wall -s tb_axi -o build/axi.vvp \
  labs/axi/axi_lite_regs.sv labs/axi/tb_axi.sv
vvp build/axi.vvp +VCD
```

성공하면 `PASS AXI writes=8 reads=13 expected_errors=5`가 나옵니다. `build/axi.vcd`에서 AW·W·B의 VALID와 READY, 내부 `have_addr`·`have_data`·`commit`을 한 묶음으로 보고, AR·R과 `scratch`를 다른 묶음으로 봅니다.

| 테스트벤치 위치 | 입력 조건 | 검사할 실패 |
|---|---|---|
| 26~41행 | 채널별 수락 수 집계 | AW와 W가 짝을 이루기 전 B가 나오거나 AR보다 R이 먼저 나오는 경우 |
| 43~63행 | 수락 후 주소·데이터에 X 대입 | 저장해 둔 값 대신 나중의 입력 핀을 참조하는 실수 |
| 65~124행 | BREADY·RREADY를 늦춤 | 응답이 먼저 사라지거나 기다리는 중 데이터가 바뀌는 경우 |
| 131~138행 | AW만 받은 뒤 리셋 | 주소칸이 비워지지 않아 후속 전송과 섞이는 경우 |
| 144~150행 | AW 먼저, W 먼저, 동시 도착, 마스크 0 | 입력 순서에 따른 손실이나 잘못된 바이트 선택 |
| 152~156행 | R을 6클록 붙잡고 같은 주소에 쓰기 | 보류 중인 읽기 결과가 새 값으로 바뀌는 경우 |
| 157~164행 | 읽기 전용, 비정렬, 상위 주소 차이, 미정의 주소 | 오류를 놓치거나 정상 레지스터까지 바꾸는 경우 |

특히 152~156행을 자세히 봅니다. SCRATCH에 `0xCAFEBABE`가 있습니다. AR을 받으면 설계 86~100행은 이 값을 RDATA 레지스터에 담습니다. 그 응답을 받지 않고 기다리는 동안 `0x76543210`의 3번과 1번 바이트를 새로 씁니다. 저장값은 `0x76FE32BE`가 되지만, 보류 중인 RDATA는 `0xCAFEBABE`를 유지해야 합니다. 다음 읽기에서만 변경된 값이 나옵니다. 저장소에 직접 연결한 조합 출력이 이 시험에서 왜 문제가 되는지 설명해 보세요.

## 5.6 C 코드의 포인터 한 칸은 몇 바이트인가

기준 바이트 주소를 0x4000으로 가정합니다. 바이트 단위 정수 주소에 4를 더하면 0x4004입니다. 32비트 원소 포인터를 네 칸 옮기면 0x4010입니다. SCRATCH를 쓰려면 포인터 한 칸만 이동합니다. 확인되지 않은 물리 주소에 직접 접근하지 말고 [C 모델](../labs/board/regs.c)에서 먼저 검산하세요.

| CPU의 의도 | 버스에 전달할 오프셋 | 설계에서 일어날 일 |
|---|---|---|
| 첫 번째 제어 워드 변경 | 0 | 허용한 바이트만 CONTROL로 복사합니다. |
| 두 번째 워드 읽기 | 4 | AR 수락 시 SCRATCH를 저장합니다. |
| 상수 ID 덮어쓰기 | 8 | SLVERR를 반환하고 내용을 유지합니다. |
| 32비트 포인터를 네 칸 이동 | 16 | 디코더 범위 밖입니다. |

CPU가 32비트 쓰기 한 번을 요청한다고 모든 플랫폼에서 임의의 WSTRB 조합을 지정할 수 있는 것은 아닙니다. 시뮬레이션에서는 버스 드라이버로 0101을 직접 구동하고, 실제 시스템에서는 CPU가 생성한 전송 폭과 브리지 변환 결과를 ILA로 관찰합니다. 여기서 전송 폭, 접근 정렬 정책과 바이트 선택은 각각 다른 질문입니다.

## 5.7 마스크 결함 재현과 추가 문제

```bash
mkdir -p build
sed 's/if (mask\[lane\])/if (mask[3-lane])/' \
  labs/axi/axi_lite_regs.sv > build/axi_swapped.sv
iverilog -g2012 -s tb_axi -o build/axi_swapped.vvp \
  build/axi_swapped.sv labs/axi/tb_axi.sv
vvp build/axi_swapped.vvp
```

마스크의 비트 순서를 반대로 연결한 결함입니다. 전체 쓰기 `1111`에서는 차이가 없지만 부분 쓰기 `0101`에서 `aa22cc44`가 나와 기대값 `11bb33dd`와 어긋나야 합니다. 정상 결과와 실패 결과를 함께 보관하고, 어느 두 바이트를 바꿨어야 했는지 파형에 표시하세요.

추가 문제로 네 비트 마스크 16개를 모두 순회해 보세요. 매번 기존값을 다시 쓰고, 다음 쓰기의 각 바이트가 모두 다르도록 값을 정합니다. 기대값 계산에는 설계의 함수를 호출하지 말고 각 바이트의 선택 결과를 직접 조합하세요. 마지막에 전송 수 검사도 새 시나리오에 맞춰 고칩니다. 이 실험에서 확인한 범위와 아직 확인하지 않은 연속 요청·더 긴 응답 정지 조건을 나눠 제출하면 됩니다.
