# AXI-Lite 5채널 트레이스 검사

[실행 코드](../src/axi.rs) · [검사 코드](../tests/axi.rs) · [정상 CSV](../fixtures/axi_good.csv) · [오류 CSV](../fixtures/axi_bad.csv)

## 1. 문제 정의

AXI-Lite의 쓰기 주소 AW, 쓰기 데이터 W, 쓰기 응답 B, 읽기 주소 AR, 읽기 응답 R은 별도 채널입니다. 이 모델은 32비트 데이터 폭, WSTRB 4비트, 단일 순서의 outstanding 요청을 다룹니다. 트레이스는 reset 후 빈 상태에서 시작하고 모든 요청을 완료한 시점에 끝나야 합니다. reset 이벤트나 타이밍 기반 CDC는 수집 형식에 포함하지 않습니다.

```text
AW (addr) ----> address FIFO ---+
                                +--> pending write FIFO --> B
W (data,strb)-> data FIFO ------+

AR (addr) --------------------------> pending read FIFO --> R
```

AW와 W는 같은 사이클일 필요가 없습니다. 각 채널에서 VALID && READY인 경우에만 accept하며 순서대로 결합합니다. response는 이전 사이클에서 받아들인 요청을 소비합니다. 이는 이 모니터의 sampled cycle 계약이며 실제 인터페이스의 세부 타이밍 측정은 별도입니다.

## 2. 스톨과 응답 계약

- 각 채널에서 VALID=1, READY=0인 샘플 이후 전송되기 전까지 VALID와 payload를 유지해야 합니다.
- B/R 응답이 유효하면 이전에 받은 해당 요청이 있어야 합니다.
- WSTRB의 범위는 0..15, B/R response는 OKAY(0), SLVERR(2), DECERR(3)입니다.
- 각 내부 queue의 최대 길이는 설정한 depth를 넘지 않아야 합니다.
- finish에서 미완료 요청 또는 유지 중인 VALID를 확인합니다.

Monitor::observe는 복제한 상태에서 한 사이클의 검사를 수행하고 성공 때만 상태를 교체합니다. 거절된 샘플 이후 상태가 부분적으로 갱신되어 다음 분석이 잘못되는 문제를 줄입니다. 복제 비용이 있으므로 대규모 캡처에는 이벤트 기반 상태 rollback 또는 다른 설계가 필요할 수 있습니다.

## 3. 입력 파일과 CLI

CSV 헤더는 아래 17개 열을 순서대로 요구합니다. 데이터는 10진수이며 *_v/*_r은 0 또는 1입니다. ILA 원본 파일을 그대로 입력하는 범용 importer는 아닙니다. 실제 ILA에서 가져온 파일은 수집 신호를 이 열에 맞춰 정규화해야 합니다.

```text
aw_v,aw_r,aw_addr,w_v,w_r,w_data,w_strb,b_v,b_r,b_resp,ar_v,ar_r,ar_addr,r_v,r_r,r_data,r_resp
```

```bash
cargo run --offline --quiet -- axi-check fixtures/axi_good.csv 2
cargo run --offline --quiet -- axi-check fixtures/axi_bad.csv 2
```

정상 fixture는 W가 AW보다 먼저 도착하고, B와 R이 stalled 상태에서 다음 사이클에 완료되는 4개 샘플입니다. 실제 출력은 PASS AXI cycles=4 responses=2입니다. 오류 fixture는 stalled AWADDR를 4에서 8로 바꿉니다. 실제 출력은 FAIL line 3: PayloadChanged("AW")입니다. 49개 AW/W 도착 시간 조합도 테스트합니다.

## 4. 프로토콜이 맞아도 값은 틀릴 수 있음

이 모니터는 B/R 응답의 연관성과 채널 계약을 검사하며 반환 데이터가 기대 레지스터 값과 같은지까지 알지 못합니다. 그 검사는 [Scoreboard](scoreboard.md)가 독립적으로 수행합니다. SLVERR/DECERR는 프로토콜 자체의 오류가 아니라 정상적으로 인코딩된 장치 응답일 수 있습니다.

참고: [Arm AMBA AXI/ACE IHI 0022H](https://developer.arm.com/documentation/ihi0022/h/)의 채널 핸드셰이크 및 AXI4-Lite 설명. 이 자료는 축소 모형이며 전체 사양에 대한 적합성 판정을 대신하지 않습니다.
