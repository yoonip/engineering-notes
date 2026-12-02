# 비동기 펄스와 이벤트 전달 | Asynchronous Pulse and Event Transfer

[RTL 설계 목차](../README.md) · [FSM과 동기 FIFO](FSM과FIFO_synchronous-fifo-invariants.md) · [클록 경계와 리셋 순서 검증](../../../PostSilicon검증_post-silicon-validation/심화검증_advanced/35-클록경계와리셋순서검증_cdc-rdc-validation.md)

클록이 다른 두 블록을 연결할 때에는 그 신호가 현재 상태를 뜻하는지, 처리해야 할 사건 한 건을 뜻하는지부터 정합니다. 예를 들어 충분히 오래 유지되는 `link_up`은 상태이고, 센서 샘플의 `done`을 세어야 한다면 이벤트입니다. 수신 쪽이 느린 경우 `done`을 그대로 두 개의 플립플롭에 연결해도 하나도 받지 못할 수 있습니다. 이 글은 같은 요청을 레벨, 토글, 요청·응답의 세 경로에서 보여 줍니다.

## 짧은 레벨 펄스가 사라지는 시점

2단 동기화기는 수신 클록으로 첫 플립플롭을 읽고 다음 플립플롭에서 한 번 더 받는 구조입니다. 첫 단의 출력이 메타안정성으로 늦게 결정될 수 있으므로, 다른 논리는 마지막 단의 출력만 사용합니다. 첫 단이 클록 사이에 지나간 펄스를 관측하지 못하면 둘째 단에 넘길 `1`도 생기지 않습니다. [Altera Quartus Prime Pro 25.1 §4.1 동기화와 메타안정성](https://docs.altera.com/r/docs/683082/25.1/quartus-prime-pro-edition-user-guide/metastability-analysis-in-the-quartus-prime-software)

실습에서 송신 클록 주기는 4 ns, 수신 클록 주기는 30 ns입니다. 송신 레지스터의 펄스가 18 ns에 올라가고 다음 송신 에지인 22 ns에 내려갑니다. 수신 상승 에지는 15 ns와 45 ns에 있으므로 양쪽에서 모두 `0`을 읽습니다. 펄스가 넓더라도 같은 조건에서 매번 잡히려면 최악의 클록 간격과 정지 가능성, 샘플링 여유를 고려해야 합니다. 수신 클록이 멈출 수 있는 동안에도 이벤트가 중요하다면 펄스 폭만 늘리는 것으로는 전달을 보장하기 어렵습니다.

| 시각 | 송신 레벨 | 수신 경로에서 일어난 일 |
| ---: | --- | --- |
| 15 ns | `0` | 수신 첫 단이 `0`을 읽습니다. |
| 18 ns | `0 → 1` | 송신 레지스터가 펄스를 올립니다. |
| 22 ns | `1 → 0` | 송신 레지스터가 펄스를 내립니다. |
| 45 ns | `0` | 수신 첫 단이 다시 `0`을 읽습니다. |

## 토글 비트와 이벤트 사이의 간격

송신 쪽에서 이벤트마다 한 비트의 값을 뒤집으면 짧은 펄스 대신 다음 이벤트까지 유지되는 상태가 생깁니다. 수신 쪽은 그 비트를 동기화한 뒤 직전 값과 XOR합니다. 현재와 직전 값이 다를 때만 XOR가 `1`입니다. 실습에서 18 ns의 토글을 수신 첫 단은 45 ns, 둘째 단은 75 ns에 래치합니다. 등록된 수신 이벤트는 다음 에지인 105 ns에 나타납니다.

수신 첫 단이 두 번의 토글 사이에 샘플링하지 못하면 `1 → 0 → 1`은 양쪽 샘플에서 모두 `1`로 보입니다. 실습의 두 요청은 138 ns와 146 ns에 들어와 수신 클록 135 ns와 165 ns 사이에서 서로 상쇄됩니다. 동기화 단수를 늘려도 출발점과 도착점이 같은 두 번의 토글을 복구할 수는 없습니다.

AMD의 `XPM_CDC_PULSE`를 사용한다면 UG974 2024.1은 이전 `src_pulse`의 하강에서 다음 `src_pulse`의 상승까지 최소 `2 × max(송신 주기, 수신 주기)`를 요구합니다. 이는 피드백을 가진 해당 매크로의 사용 조건입니다. 실습의 단순 토글 회로나 다른 라이브러리는 자체 전달 조건과 리셋 계약을 확인합니다. [AMD UG974 2024.1 `XPM_CDC_PULSE`](https://docs.amd.com/r/2024.1-English/ug974-vivado-ultrascale-libraries/XPM_CDC_PULSE)

## 요청·응답으로 수락 여부 명시

송신 쪽의 요청 비트 `request`와 송신 쪽으로 돌아온 응답 비트 `ack_sync`가 같으면 이전 요청의 처리가 확인된 상태입니다. 새 이벤트를 수락한 에지에서 `request`를 뒤집고, 응답이 돌아올 때까지 그대로 둡니다. 수신 쪽은 동기화한 요청과 현지 응답이 다르면 새 이벤트를 한 번 처리하고, 그 요청 값으로 응답을 갱신합니다. 이 실습은 수신 내부에서 즉시 처리합니다. 수신이 멈추거나 준비되지 않을 수 있는 제품에서는 실제 수락을 확인한 뒤 응답을 바꿉니다.

```mermaid
sequenceDiagram
    participant S as 송신 도메인
    participant D as 수신 도메인
    Note over S,D: 요청과 응답이 같은 상태에서 시작
    S->>D: 수락한 이벤트에서 요청 비트 반전
    Note over S: 응답이 돌아올 때까지 다음 요청 보류
    Note over D: 동기화한 요청과 응답이 다르면 처리
    D-->>S: 처리 완료 후 응답을 요청 값으로 갱신
    Note over S: 동기화한 응답과 요청이 같으면 재수락
```

송신과 수신이 모두 실행되고, 처리할 때까지 요청을 유지하며, 별도의 리셋에 의해 상태가 끊기지 않는 동안 한 건씩 전송할 수 있습니다. 실습에서는 첫 요청이 처리 중인 146 ns에 두 번째 요청이 한 사이클만 올라옵니다. `ready=0`이라 수락되지 않고, 송신 측에서 238 ns에 다시 제시합니다. 모든 요청을 보존해야 한다면 송신 쪽이 `ready`가 될 때까지 대기열에 두거나 유효 신호를 유지합니다. 여러 요청이 쌓일 수 있는 경로에는 비동기 FIFO의 깊이와 가득 찼을 때의 동작을 정합니다. [AMD UG974 2023.2 `XPM_CDC_HANDSHAKE`의 완료 조건](https://docs.amd.com/r/2023.2-English/ug974-vivado-ultrascale-libraries/XPM_CDC_HANDSHAKE) · [비동기 FIFO 포인터와 리셋 실습](../../../예제_examples/실무검증_practical-validation/cdc_async_fifo/README.md)

같은 이벤트에 데이터가 있다면 요청 중간에 버스 내용을 바꾸지 않도록 수명도 정합니다. 수신 쪽에 여러 비트의 값이 한 단어로 도달해야 하는 경우에는 각 비트에 개별 동기화기를 붙여도 같은 시점의 단어를 받는다는 보장이 없습니다. 데이터가 안정될 때 캡처하는 전송 핸드셰이크 또는 도메인 간 FIFO가 필요합니다. 이 문서의 RTL은 데이터가 없는 이벤트만 다룹니다. [AMD PG382 버스 핸드셰이크](https://docs.amd.com/r/en-US/xpm_cdc_gen/XPM_CDC_HANDSHAKE?contentId=33GxD44GIcOfsOSgcnitmg)

## 리셋 후 다시 요청을 받는 조건

요청과 응답이 모두 `1`인 상태에서 수신 도메인만 리셋하면 수신의 응답은 `0`이 됩니다. 송신 요청 `1`은 남아 있으므로, 리셋이 풀린 뒤 그 요청을 다시 동기화하면 수신은 새로운 건으로 판단할 수 있습니다. 반대로 처리 도중 초기화하면 수락 기록과 응답이 사라져 송신이 대기하거나 이벤트를 잃을 수 있습니다. 재설정 경계까지 순서와 횟수를 보존해야 한다면 상위 계층이 식별자와 재처리 규칙을 갖거나, 양쪽 상태를 같은 기준으로 되돌리는 절차가 필요합니다.

실습의 정상 시작은 두 클록이 움직이는 상태에서 두 도메인의 리셋을 유지해 요청, 응답, 동기화기, 에지 기록을 모두 `0`으로 맞춥니다. 애플리케이션에서는 양쪽이 리셋 완료를 확인하고 새로운 요청을 허용하는 시점까지 규약에 기록합니다. 처리 중 리셋이 불가피하면 보류 중이던 이벤트를 폐기할지, 다시 보내도 되는지 정합니다. AMD 펄스 매크로에 옵션 리셋을 사용할 때도 두 리셋을 동시에 유지해야 하는 시간이 문서에 따로 나와 있습니다. [AMD UG974 2024.1 `XPM_CDC_PULSE` 리셋 규약](https://docs.amd.com/r/2024.1-English/ug974-vivado-ultrascale-libraries/XPM_CDC_PULSE)

## RTL 시뮬레이션의 결과

[비교 RTL](../../../예제_examples/공학기초_foundations/cdc-event/cdc_event.sv)과 [자체 판정 테스트벤치](../../../예제_examples/공학기초_foundations/cdc-event/tb_cdc_event.sv)는 별도 장비 없이 Icarus Verilog 13.0에서 실행했습니다. 두 클록의 상승 에지를 따로 정하고 그 사이에 가상 요청을 넣었습니다. 테스트벤치는 손으로 계산한 수신 시각과 출력 횟수를 대조하고 예상과 다르면 `$fatal`로 종료합니다.

| 상황 | 송신 쪽 관측 | 실제 로컬 수신 이벤트 |
| --- | --- | --- |
| 두 수신 에지 사이의 짧은 펄스 | 18 ns 제시·수락 | 105 ns에 토글과 요청·응답 각 1건, 레벨 0건 |
| 두 토글이 수신 샘플 사이에서 상쇄 | 138 ns 수락, 146 ns는 `ready=0` | 225 ns에 수락한 요청 1건, 토글과 레벨 0건 |
| 수락하지 않은 요청을 다시 제시 | 238 ns 재제시·수락 | 315 ns에 토글과 요청·응답 각 1건 |
| 수신 도메인만 331~346 ns 리셋 | 새 요청 없음 | 435 ns에 기존 요청이 다시 1건 발생 |
| 양쪽 리셋 후 펄스가 수신 에지와 겹침 | 494 ns 제시·수락, 레벨은 495 ns 에지에 잡힘 | 555 ns에 세 경로 각 1건 |

레벨과 토글에서의 누락, 수신만 재설정했을 때의 중복은 모두 의도적으로 검출하는 반례입니다. 테스트벤치가 성공했다는 것은 반례와 정상 동작이 위 표에 맞게 관측됐다는 뜻입니다.

별도 사본에서 요청 비트를 뒤집는 조건 중 `src_ready`를 뺐더니, 수신 쪽에서 두 번째 수락 건을 기다리던 횟수 검사가 실패했습니다. 정상 코드와 같은 시간 조건에서 실행한 대조입니다.

```systemverilog
assign src_ready = !src_rst && (src_request == src_ack_sync[1]); // 리셋이 풀리고 응답까지 돌아왔을 때 수락합니다.
if (src_attempt && src_ready) // 송신 클록 에지에서 요청과 수락 가능 상태를 함께 확인합니다.
    src_request <= ~src_request; // 논블로킹 대입으로 수락한 이벤트마다 요청 비트를 뒤집습니다.
```

저장소 루트에서 PowerShell로 실행합니다. `iverilog`와 `vvp`가 실행 경로에 있어야 합니다. `+vcd=`를 주면 표시한 경로에 파형 파일을 저장합니다.

```powershell
Push-Location '예제_examples/공학기초_foundations/cdc-event'  # 실습 폴더로 이동하고 이전 위치를 기억합니다.
$out = Join-Path ([IO.Path]::GetTempPath()) ('cdc-event-' + [guid]::NewGuid())  # 임시 폴더 아래의 고유 이름을 만듭니다.
iverilog -g2012 -Wall -s tb_cdc_event -o "$out.vvp" cdc_event.sv tb_cdc_event.sv  # SystemVerilog로 컴파일하고 테스트벤치를 최상위로 지정합니다.
if ($LASTEXITCODE -eq 0) { vvp "$out.vvp" "+vcd=$out.vcd" }  # 컴파일에 성공한 경우에만 실행하고 파형을 저장합니다.
Pop-Location  # 명령을 시작하기 전 위치로 돌아갑니다.
```

## 실제 설계에 적용할 때 볼 자료

기능 시뮬레이션은 레벨 누락이나 핸드셰이크 규약 위반을 확인하는 데 유용합니다. 이 시뮬레이션에는 플립플롭의 아날로그 정착이나 메타안정성이 포함되지 않습니다. 합성과 배치 이후에는 동기화 구조, 첫 단의 팬아웃과 단 사이 경로, 클록 정의·제약, 리셋 구조를 CDC·RDC 및 타이밍 도구에서 확인합니다. 평균 고장 간격(MTBF)은 소자의 특성과 실제 동작 조건, 클록과 데이터 전이율, 사용 가능한 정착 시간에 의존하는 통계적 추정입니다. 두 단으로 만들었다는 사실이나 시뮬레이터의 `PASS`만으로 제품의 MTBF를 산정할 수 없습니다. [AMD Vivado UG906 2024.2 `report_cdc`](https://docs.amd.com/r/2024.2-English/ug906-vivado-design-analysis/Report-Clock-Domain-Crossings) · [Altera Quartus Prime Standard §3.2 MTBF 보고](https://docs.altera.com/r/docs/683323/18.1/quartus-prime-standard-edition-user-guide-design-recommendations/metastability-and-mtbf-reporting)

## English

A level pulse can be shorter than the gap between destination clock edges. A toggle holds the change long enough for an isolated event, but two toggles between samples can cancel. A closed-loop request and acknowledgement make acceptance visible and allow the producer to wait or queue work. Reset coordination belongs to the protocol. The SystemVerilog exercise verifies these digital behaviors and leaves metastability and MTBF to implementation analysis.
