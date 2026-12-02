# 스키드 버퍼로 READY 경로 끊기 | Breaking the READY Path with a Skid Buffer

[SoC 연결 구조](../README.md) · [ready/valid의 기초와 Python 모델](준비된순간에만옮기기_ready-valid-backpressure.md) · [English](#english)

FPGA에서 센서 처리 블록이 DMA로 데이터를 보낸다고 가정합니다. DMA 쪽이 잠시 바쁘면 `READY`를 내려 전송을 멈춥니다. 여러 블록이 이 신호를 조합 논리로 이어 보내면 수신기에서 송신기까지 한 클록 안에 통과해야 하는 경로가 길어집니다. 이 역방향 경로를 레지스터로 나누려면, 수신기가 멈추는 순간에도 송신기가 이미 내놓은 데이터를 받아 둘 자리가 필요합니다. 스키드 버퍼(skid buffer)는 이런 자리까지 확보한 짧은 버퍼입니다.

## 빈 슬롯이 하나 더 필요한 이유

공통 클록의 상승 에지에서 `VALID=1`과 `READY=1`이 동시에 보이면 한 번 전송합니다. 그때 함께 이동하는 데이터와 프레임 끝 표시 등의 묶음을 전송 단위(beat)라고 부릅니다. 송신기가 전송 묶음을 내놓았는데 아직 수락되지 않았다면 `VALID`와 묶음의 값을 그대로 유지합니다. [Arm IHI 0022H §A3.2.1, 채널 전송과 신호 유지](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=41)

출력 자리가 한 칸뿐이면 차 있는 동안 입력을 막아야 합니다. 출력할 수 있는 같은 에지에 다음 데이터까지 받아 처리할 수도 있지만, 그 결정을 현재 수신기 `READY`로 내리면 끊으려던 조합 경로가 생깁니다. 반대로 수신 정지 통보만 한 에지 늦추고 여분을 두지 않으면, 직전 수락 약속대로 들어온 데이터를 보관하지 못할 수 있습니다.

이 실습에서는 한 칸을 출력용 `head`로, 한 칸을 여분 `spill`로 둡니다. 앞 칸만 찬 순간 수신기가 멈춰도 다음 입력은 여분에 저장됩니다. 두 칸이 모두 차면 입력 쪽 `READY`가 낮아집니다. 그다음 수신기가 다시 움직이면 앞 칸을 내보내고 여분에 있던 데이터를 앞으로 옮깁니다. 입력 `READY`는 현재의 등록된 점유량만 보고 정해지므로, 수신기 `READY`가 바뀐 값이 같은 사이클에 입력으로 전달되지 않습니다.

| 구조 | 준비 신호가 돌아오는 경로 | 항상 받을 수 있는 수신기에서의 동작 |
| --- | --- | --- |
| 전선으로 직접 연결 | 수신기 `READY`가 송신기까지 이어집니다. | 저장 지연 없이 매 에지 전송할 수 있습니다. |
| 한 칸, 점유량으로 입력 `READY` 결정 | 현재 저장 여부가 입력 `READY`를 정합니다. | 받는 에지와 내보내는 에지가 번갈아 옵니다. |
| 두 칸, 점유량으로 입력 `READY` 결정 | 현재 저장량이 입력 `READY`를 정합니다. | 처음 한 에지 뒤부터, 양쪽이 계속 준비되면 매 에지 전송할 수 있습니다. |

표의 한 칸과 두 칸은 같은 실습 RTL의 설정입니다. 상용 예로 AMD PG373 v2.1도 1단 Light-Weight 모드에서는 전송마다 한 사이클이 비고, 2칸 Fully-Registered 모드에서는 한 사이클의 초기 지연 뒤 연속 전송할 수 있다고 설명합니다. Arm IHI 0022H는 AXI 인터페이스의 입출력 사이 조합 경로를 금지합니다. 아래 RTL은 단일 클록에 놓인 순서 보장 채널을 실습하는 코드입니다. 주소·응답 등 다른 채널의 연결은 AXI4-Lite 쓰기 실습에서 다룹니다. [AMD PG373 v2.1, Light-Weight](https://docs.amd.com/r/en-US/pg373-axi-register-slice/Light-Weight) · [Fully-Registered](https://docs.amd.com/r/en-US/pg373-axi-register-slice/Fully-Registered) · [Arm IHI 0022H §A3.1.1](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=40) · [AXI4-Lite 쓰기 실습](AXILite쓰기주소데이터와바이트마스크_axi-lite-write-and-byte-strobes.md)

## 수신기가 멈췄다가 다시 받을 때

테스트에서는 A, B, C 세 건을 차례로 보냈습니다. 수신기는 A가 앞 칸에 들어간 다음 두 에지 동안 멈췄습니다. A·B·C의 8비트 데이터 값은 각각 `0x65`, `0x66`, `0x68`입니다. 여기에 1비트 표시 두 개를 붙였으며, C에는 프레임 끝 표시가 설정되어 있습니다. 표의 수락 판단은 에지 직전 신호로 읽었습니다.

| 에지 | 직전 점유량 | 송신기 제시 | 수신기 `READY` | 입력 수락 | 출력 수락 | 직후 점유량 |
| --- | ---: | --- | ---: | --- | --- | ---: |
| E1 | 0 | A | 1 | A | — | 1 |
| E2 | 1 | B | 0 | B | — | 2 |
| E3 | 2 | C | 0 | — | — | 2 |
| E4 | 2 | C | 1 | — | A | 1 |
| E5 | 1 | C | 1 | C | B | 1 |
| E6 | 1 | — | 1 | — | C | 0 |

![Icarus에서 캡처한 두 칸 스키드 버퍼의 정지와 회복 파형. E4에서는 출력만, E5에서는 입력과 출력이 함께 수락됩니다.](../../../예제_examples/공학기초_foundations/skid-buffer/skid-stall-waveform.png)

파형은 Icarus에서 기록한 VCD의 120–180 ns 구간입니다. 점선은 상승 에지이며, `s_payload`와 `m_payload`의 16진값은 부가 표시 두 개를 포함합니다. 유효하지 않은 구간은 줄표로 표시했습니다.

E2에서 B가 들어와도 정지 중인 출력 A의 데이터와 부가 신호는 유지됩니다. E4에는 수신기가 A를 가져가지만, 에지 직전에는 버퍼가 가득 차 있어 C를 동시에 받지 않습니다. E5에서 C를 받는 동안 B가 나가므로 출력은 E4–E6에 연속됩니다. 가득 찬 상태에서 벗어나는 첫 에지에 입력이 잠깐 기다리는 것과 출력이 한 사이클 쉬는 것은 서로 다른 현상입니다.

## RTL에서 수락과 이동을 나눕니다

[SystemVerilog RTL](../../../예제_examples/공학기초_foundations/skid-buffer/rv_skid_buffer.sv)에서 `used`는 점유량을 기억합니다. `push`와 `pop`은 각 인터페이스의 두 신호를 조합한 값입니다. 상승 에지에서 이 값을 읽어 저장 상태를 갱신합니다.

```systemverilog
assign s_ready = (used < CAPACITY);    // assign은 조합 출력을 연결합니다. 빈 칸이 있으면 입력을 받습니다.
assign m_valid = (used != 0);         // !=로 점유량이 0보다 큰지 확인합니다.
assign m_payload = head;              // head에 저장한 데이터와 부가 신호를 한 묶음으로 내보냅니다.
assign push = s_valid && s_ready;      // &&는 두 조건이 모두 참일 때 입력 수락을 표시합니다.
assign pop = m_valid && m_ready;      // 출력 쪽에서도 같은 규칙으로 수락을 표시합니다.
```

| 에지에서 일어난 일 | 저장 동작 |
| --- | --- |
| 입력만 수락 | 비어 있으면 `head`에, 하나가 있으면 `spill`에 저장합니다. 점유량을 1 늘립니다. |
| 출력만 수락 | 두 칸이 차 있었다면 `spill`을 `head`로 옮깁니다. 점유량을 1 줄입니다. |
| 양쪽 수락 | 두 칸 모드에서 한 칸이 차 있을 때 일어납니다. 옛 `head`가 출력되고 새 입력이 그 자리를 채웁니다. 점유량은 그대로입니다. |
| 수락 없음 | 저장 상태를 유지합니다. |

`reset`은 이 실습에서 사용하는 능동 높음 동기 리셋입니다. 상승 에지에서 리셋이 들어오면 두 칸에 남은 데이터를 버리고 점유량을 0으로 만듭니다. 해당 에지에서는 전송을 세지 않습니다. 제품에 적용할 때에는 버퍼만 비워도 상위의 전송이나 프레임 상태와 맞는지 확인합니다. 서로 다른 클록 사이에서는 비동기 FIFO 등으로 클록 도메인 경계를 별도로 처리합니다. [Arm IHI 0022H §A3.1.2, AXI의 별도 리셋 계약](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=40) · [ready/valid의 적용 범위](준비된순간에만옮기기_ready-valid-backpressure.md)

## 검산 코드와 실행 결과

[테스트벤치](../../../예제_examples/공학기초_foundations/skid-buffer/tb_rv_skid_buffer.sv)는 내부의 `head`나 `spill`을 정답으로 삼지 않습니다. 입력에서 실제로 수락한 묶음을 별도 배열에 넣고, 출력으로 제시된 묶음을 배열의 맨 앞 값과 비교합니다. 출력이 정지해 있는 동안 `VALID`와 전체 묶음이 유지되는지도 확인합니다. 준비 신호를 유사난수로 바꾸는 400사이클은 두 설정에서 같은 시드와 규칙을 사용합니다. 입력이 밀릴 때에는 이미 제시한 값을 그대로 두고, 마지막에 남은 데이터를 모두 내보냅니다.

Icarus Verilog 13.0과 Python 3.13.14에서 재현한 값입니다.

| 검사 | 한 칸 | 두 칸 |
| --- | ---: | ---: |
| 항상 준비된 수신기에 8개 전달, 첫 출력부터 끝 출력까지의 에지 수 | 15 | 8 |
| 첫 입력 수락부터 첫 출력 수락까지의 클록 수 | 1 | 1 |
| 연속 두 출력 수락 사이의 간격, 항상 준비된 수신기 | 2클록 | 1클록 |
| 유사난수 구간 및 비우기에서 수락한 입력과 출력 | 168 / 168 | 254 / 254 |
| 가득 찬 상태에서 리셋한 뒤 새로 보낸 한 건 | 새 데이터만 출력 | 새 데이터만 출력 |

실행 도구는 임시 사본 두 개의 한 줄을 각각 바꾸고 실패도 검사합니다. 첫째로 `spill`을 앞으로 복사하는 대신 0을 넣으면, B의 기대값 `0x066` 대신 `0x000`이 나와 순서·값 검사에서 걸립니다. 둘째로 `s_ready`에 `m_ready`를 OR로 직접 연결하면, 가득 찬 상태에서 수신기만 준비되었을 때 입력이 준비되었다고 잘못 표시합니다. 두 경우 모두 지정한 검사 메시지와 실패 종료 코드를 확인했습니다.

저장소 루트에서 `iverilog`와 `vvp`를 실행 경로에 둔 뒤 [검증 도구](../../../예제_examples/공학기초_foundations/skid-buffer/verify_skid_buffer.py)를 실행합니다. `--vcd`에 새 경로를 주면 두 칸 설정의 신호 변화를 VCD(Value Change Dump) 파일에 기록합니다.

```powershell
$trace = Join-Path ([IO.Path]::GetTempPath()) ('skid-' + [guid]::NewGuid() + '.vcd')  # 임시 폴더에 고유한 파형 파일 이름을 정합니다.
python -B '예제_examples/공학기초_foundations/skid-buffer/verify_skid_buffer.py' --vcd $trace  # 두 설정과 두 결함을 실행하고 파형을 저장합니다.
```

## 보드에서 같은 증상을 좁히는 순서

DMA 앞 입력에서 프레임이 가끔 짧아진다면, 클록마다 `VALID`의 높음을 세는 대신 양쪽의 `VALID && READY`를 각각 세어 전송 수를 비교합니다. 같은 파형에 데이터, 프레임 끝 표시, 버퍼 점유량을 넣고 `READY`가 내려가기 직전과 다시 올라온 직후의 값을 봅니다. 버퍼를 모두 비운 뒤 같은 프레임의 입력·출력 수가 같고 순서도 유지되는지 확인합니다. 센서 쪽에서 물리적으로 샘플 생성을 멈출 수 없다면, 이 작은 버퍼가 감당할 수 있는 정지 시간보다 긴 경우를 따로 설계해야 합니다. 예를 들어 캡처 FIFO 용량을 예상 정지 시간에 맞추고 넘친 횟수를 별도로 기록할 수 있습니다.

가령 100 MHz에서 매 클록 16비트 샘플을 전달하면 채널의 이론상 샘플 데이터율은 초당 200 MB입니다. 같은 조건에서 두 클록마다 한 샘플이면 초당 100 MB입니다. 실제 처리량은 수신기 정지 빈도와 앞뒤 블록의 처리 속도에 따라 달라집니다. 이 글의 검증은 RTL 시뮬레이션이고, 보드 처리량과 배치·배선 뒤 READY 경로 타이밍은 따로 측정할 항목입니다.

## English

This lab implements an ordered ready/valid channel with one or two slots. The upstream READY signal depends on registered occupancy. In the two-slot case, a spare entry accepts one beat when the consumer stalls with a beat already at the head. When a full buffer resumes, the first departing beat frees space for the next input edge. The output can drain continuously while the upstream sender waits for that one edge.

The testbench keeps an independent list of accepted payloads, including two sideband bits. With an always-ready sink, eight outputs span 15 edges with one slot and eight edges with two slots. Both first-beat latencies are one cycle. The varied-traffic and reset tests check ordering, no loss or duplication of uncanceled beats, and stable output under stall. Mutants that discard the spill word or reintroduce the combinational READY path both fail. These are Icarus Verilog results for the educational RTL. [Arm protocol specification](https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/IHI0022H_amba_axi_protocol_spec.pdf#page=40) · [AMD PG373 v2.1 Performance](https://docs.amd.com/r/en-US/pg373-axi-register-slice/Performance)
