# 이더넷 링크와 PCIe 동시 부하 | Ethernet Links and Concurrent PCIe Load

[목차로 돌아가기](README.md)

이더넷 링크가 1 Gbps로 연결되어도 애플리케이션이 데이터를 그 속도로 받는다는 뜻은 아닙니다. 반대로 PCIe 검증을 같이 돌릴 때 응답이 늦어진다고 해서 PCIe 링크에 오류가 생긴 것은 아닙니다. 물리 링크, 네트워크 경로, 요청 처리 큐의 기록을 나누어 보면 지연이 어느 구간에서 시작했는지 판단할 수 있습니다.

## 커넥터에서 애플리케이션까지

ALINX AX7015B 보드 설명서에는 PS와 PL에 각각 연결된 10/100/1000 Mbps RJ-45 포트와, PCIe 슬롯에 연결하는 x2 확장 보드가 나옵니다. 아래는 PS 쪽 포트를 선택하고 PCIe 엔드포인트가 구현된 PL 설계를 사용하는 예입니다. 물리 포트와 인식되는 PCIe 기능은 보드 리비전과 프로젝트의 핀·IP 설정에서 확인합니다. [ALINX AX7015B 사용자 매뉴얼, Ethernet과 PCIe 절](https://ax7015b-20231-v101.readthedocs.io/zh-cn/latest/AX7015B_UserManual_CN/AX7015B_UserManual.html) · [ALINX AX7015B 예제](https://github.com/alinxalinx/AX7015B_2023.1)

```mermaid
flowchart LR
    subgraph Host["Ubuntu 호스트"]
        A["네트워크 시험 프로그램"] --> NIC["Linux 네트워크 스택과 NIC"]
        H["PCIe 시험 프로그램"] --> RC["호스트 드라이버와 PCIe 루트 포트"]
    end
    NIC <-->|"직결 또는 격리 스위치"| PHY["보드의 PS 쪽 PHY"]
    PHY <--> MAC["PS의 Ethernet MAC"]
    RC <-->|"설계에 포함된 PCIe 링크"| EP["PL의 PCIe 엔드포인트"]
    MAC -.->|"설계에 따라 공유"| SHARED["DDR, 인터커넥트 또는 CPU 처리 시간"]
    EP -.->|"설계에 따라 공유"| SHARED
```

| 구간 | 하는 일 | 대표 관측값 |
| --- | --- | --- |
| 물리 계층, PHY | 케이블 쪽 전기 신호를 송수신하고 링크 상대와 동작 모드를 맞춥니다. | 링크 상태, 협상된 속도, 이중화 모드 |
| 데이터 링크 계층, MAC | MAC 주소와 프레임 형식을 사용해 송수신합니다. FCS(프레임 검사 시퀀스)를 이용해 프레임의 손상을 검출합니다. | 프레임 수, CRC/FCS 오류, 수신 누락 |
| 네트워크 계층, IP | 목적지 IP 주소에 따라 사용할 인터페이스와 다음 홉을 선택합니다. | IP 주소와 서브넷, 라우팅 결과 |
| 전송 계층, 예 UDP | 포트 번호로 데이터를 애플리케이션에 전달합니다. | 소켓의 수신 여부, 데이터그램의 길이와 개수 |
| 애플리케이션 | 요청 ID와 응답 내용을 검증하고 처리 시간을 잽니다. | 데이터 일치 여부, 지연 분포, 시간 초과와 누락 |

NIC는 호스트의 네트워크 인터페이스 장치입니다. PHY와 MAC은 같은 칩에 있을 수도 있고, 보드에서 별도 칩과 SoC 블록으로 나뉠 수도 있습니다. 스위치를 사용하면 호스트와 스위치, 스위치와 보드가 각자 링크 속도를 협상하므로 호스트의 1 Gbps 표시만으로 스위치 반대쪽 속도를 알 수 없습니다. 링크가 연결된 뒤에도 IP 주소, 포트를 받는 프로그램, 애플리케이션 검사는 각각 확인해야 합니다. [Linux 커널, SFP 및 phylink](https://docs.kernel.org/6.6/networking/sfp-phylink.html)

## 100 Mbps와 1 Gbps를 바이트 수로 비교하기

다음은 VLAN 태그가 없고 IPv4 옵션도 없으며, MTU(Maximum Transmission Unit)를 1,500바이트로 둔 전이중 Ethernet의 한 방향 계산입니다. MTU는 여기서 Ethernet이 실을 수 있는 IP 패킷의 크기입니다. IP 헤더 20바이트와 UDP 헤더 8바이트를 빼면 조각화 없이 한 프레임에 담을 수 있는 UDP 페이로드는 1,472바이트입니다. [IETF RFC 894](https://www.rfc-editor.org/rfc/rfc894.html) · [RFC 791, IPv4](https://datatracker.ietf.org/doc/html/rfc791) · [RFC 768, UDP](https://datatracker.ietf.org/doc/html/rfc768)

| 구분 | 계산 | 크기 |
| --- | --- | --- |
| 애플리케이션 페이로드 | 1,500 − 20 − 8 | 1,472바이트 |
| MAC 프레임 | Ethernet 헤더 14 + IP 패킷 1,500 + FCS 4 | 1,518바이트 |
| 프레임 한 개에 할당한 송신 시간 | 프리앰블·SFD 8 + MAC 프레임 1,518 + 프레임 사이 간격 12바이트에 해당하는 시간 | 1,538바이트에 해당하는 시간 |

프리앰블은 수신기가 프레임을 읽기 전에 동기를 잡는 패턴입니다. SFD(Start Frame Delimiter)는 그 뒤에서 시작 경계를 표시하고, 프레임 사이 간격만큼 송신기는 다음 프레임을 기다립니다. 연속 송신에서 최대 크기 프레임 하나에 할당되는 시간은 `1,538 × 8 ÷ 링크 비트율`입니다. 100 Mbps에서 123.04 µs, 1 Gbps에서 12.304 µs입니다. 최소 간격으로 연달아 보낸다고 가정한 UDP 페이로드 처리량은 `링크 비트율 × 1,472 ÷ 1,538`로 각각 약 95.71 Mbps, 957.09 Mbps입니다. [AMD PG051 v9.0, Ethernet Data Format](https://docs.amd.com/r/en-US/pg051-tri-mode-eth-mac/Ethernet-Data-Format?contentId=7ZxWQiXZKerfwFayV_hHhw) · [Frame Transmission and Interframe Gap](https://docs.amd.com/r/en-US/tri_mode_ethernet_mac/Frame-Transmission-and-Interframe-Gap?contentId=V1_o1UBy98nB0TSu9fZo4Q)

여기까지는 전송 시간만 계산한 값입니다. 작은 프레임이 많으면 같은 헤더 비중이 커집니다. 왕복 지연에는 스위치와 NIC의 큐, 인터럽트 처리, 프로세스가 CPU를 기다리는 시간도 포함됩니다. 그래서 1 Gbps 환경에서 같은 프레임을 내보내는 시간이 10분의 1이어도 실제 왕복 지연은 별도로 재야 합니다.

## Ubuntu에서 읽을 수 있는 지표

시험용 인터페이스 이름과 맞은편 시험 장비의 IP 주소를 변수에 넣은 뒤 아래를 실행합니다. 마지막 명령에서는 호스트가 해당 목적지에 어떤 경로를 사용할지 조회합니다.

```bash
ip -br link                            # -br은 인터페이스의 상태를 한 줄씩 표시합니다.
ethtool "$iface"                       # "$iface"는 인터페이스 이름 한 개이며, 속도·듀플렉스를 조회합니다.
ip -br addr show dev "$iface"          # dev 뒤의 인터페이스에 지정된 주소를 간략히 표시합니다.
ip -s -s link show dev "$iface"        # -s를 두 번 써서 수신·송신의 상세 누적 카운터를 조회합니다.
ethtool -S "$iface"                    # -S는 드라이버가 제공하는 장치 통계를 조회합니다.
ip route get "$peer"                   # "$peer"에 넣은 목적지의 경로를 로컬 커널에 질의합니다.
```

`ethtool -S`의 필드 이름과 집계 범위는 드라이버에 따라 달라집니다. `rx_crc_errors`가 늘었는지, `rx_missed_errors`처럼 장치가 버퍼 부족으로 수신하지 못한 항목이 늘었는지, 혹은 애플리케이션에서만 요청이 누락되었는지 분리합니다. 바이트 카운터와 프로그램이 직접 센 데이터 길이도 집계 경계가 다를 수 있습니다. 각 카운터를 같은 시작·종료 시점에서 읽어 차이를 계산하고, 그 사이에 드라이버 재적재나 재부팅이 있었다면 실험 구간을 다시 나눕니다. 베어메탈 보드 구성이라면 보드 측은 해당 MAC 또는 드라이버에서 읽을 수 있는 통계만 확보하고, 호스트의 통계와 섞지 않습니다. [Linux 커널, Interface Statistics](https://docs.kernel.org/networking/statistics.html) · [Ethtool netlink, LINKSTATE_GET](https://www.kernel.org/doc/html/v6.12/networking/ethtool-netlink.html)

## PCIe와 이더넷을 함께 검증할 때

같은 이미지와 드라이버, 같은 페이로드 크기와 요청 속도에서 네 조건을 비교합니다. 프레임 크기, 요청당 바이트, 큐 깊이, 준비 시간과 계측 창, CPU 설정을 함께 기록합니다. 실행 순서를 바꾸어 반복하면 온도나 시간 경과의 영향을 알아차리기 쉽습니다.

| 조건 | PCIe 시험 | 이더넷 시험 | 확인하는 것 |
| --- | --- | --- | --- |
| 유휴 | 꺼짐 | 꺼짐 | 유휴 CPU 사용량과 배경 카운터 변화 |
| PCIe 단독 | 켜짐 | 꺼짐 | PCIe 전송률, 완료 시간, 타임아웃, AER 변화 |
| 이더넷 단독 | 꺼짐 | 켜짐 | 같은 요청 속도에서의 페이로드 처리량, p99, 누락, NIC 카운터 |
| 동시 | 켜짐 | 켜짐 | 각 단독 조건과 비교해 달라진 처리량, 지연, 오류 |

p99는 완료한 요청을 지연순으로 늘어놓았을 때 99%가 그 값 안에 들어오는 경곗값입니다. 느리게 끝난 요청까지 반영하되 아예 완료되지 않은 요청은 타임아웃과 미제출 등의 별도 항목에 넣습니다. PCIe AER(Advanced Error Reporting)은 PCIe 계층에서 보고되는 오류 조사에 쓰입니다. 관련 카운터에 변화가 없으면 그 구간에 해당 계층이 오류를 보고하지 않았다는 증거로 사용할 수 있습니다. AER 활성 상태, 보고 범위, DMA 데이터 일치 여부, 소프트웨어의 타임아웃은 따로 확인합니다. [Linux 커널, PCI Express AER Driver Guide](https://docs.kernel.org/PCI/pcieaer-howto.html)

### 연습 사례 — 동시 부하에서 p99와 누락이 함께 증가한 경우

수치는 기록표를 읽는 연습을 위해 구성한 예시입니다. 각 조건에서 같은 크기의 요청 300건을 예정했고, 수집 프로그램은 요청별로 아래 네 가지 종료 상태를 하나씩 기록하기로 정했습니다. 시험 종료 뒤 기한을 넘긴 요청이 있더라도 기한 내 성공 건수에 다시 포함하지 않습니다.

| 조건 | 예정 | 호스트 큐에서 미제출 | 제출 후 타임아웃 | 기한 내 불일치 | 기한 내 성공 | 성공 요청 p99 |
| --- | --- | --- | --- | --- | --- | --- |
| 이더넷 단독 | 300 | 0 | 0 | 0 | 300 | 0.8 ms |
| 동시 | 300 | 50 | 5 | 0 | 245 | 3.5 ms |

동시 조건에서 제출된 건수는 `300 − 50 = 250`이고, 제출 후 타임아웃 비율은 `5 ÷ 250 = 2%`입니다. 예정된 요청 전체 중 기한 안에 성공한 비율은 `245 ÷ 300 ≈ 81.7%`입니다. 호스트 큐에서 제출하지 못한 50건을 네트워크에서 잃은 패킷으로 집계하면 실패 지점이 잘못 표시됩니다. 시험 프로그램에서는 요청 ID로 제출 여부를 구분하고, 뒤늦게 온 응답과 중복 응답은 별도 카운터에 남겨 타임아웃과 대조합니다.

이 예시에서는 50건이 호스트에서 제출되기 전에 누락되었습니다. 먼저 호스트 큐가 가득 찼는지 확인하고, 큐를 비우는 스레드가 CPU를 기다린 시간과 관련 인터럽트 수를 대조합니다. 부하 변수를 한 번에 하나만 바꾸어 비교합니다. 예를 들어 이더넷에서 초당 제출하려는 요청 수는 고정한 채 PCIe의 큐 깊이만 두 수준으로 바꾸고, 호스트 큐의 미제출 수와 보드의 처리 시각을 같이 살펴봅니다. CRC 오류가 동시에 증가했다면 케이블 구간과 PHY 조건도 따로 확인합니다.

실제 검증 코드를 만든다면 C 쪽은 요청 ID, 데이터 길이, 단조 시계 기반의 제출·완료 시각과 결과를 한 줄씩 남기는 데 사용할 수 있습니다. Python은 그 기록을 읽고 조건별 p99와 누락 건수를 계산하거나, 각 요청이 하나의 종료 상태에만 속하는지 확인하는 데 적합합니다. 이런 식으로 기록 형식을 맞추면 처음부터 다시 실험하지 않고도 집계 기준을 검토할 수 있습니다.

## 기술 질문과 답변

- 링크는 올라왔는데 응답이 없으면 어디부터 확인합니까? 양 끝의 속도와 전이중 여부를 읽고, 호스트가 시험망 인터페이스를 선택하는지 확인합니다. 이어 수신 카운터와 보드 프로그램의 요청 ID 기록을 확인하면 프레임 도착과 프로그램 응답을 구별할 수 있습니다.
- PCIe 동작을 같이 하면 네트워크 p99가 나빠지는 이유는 무엇입니까? 공유하는 자원이 있다면 IRQ 처리, CPU 스케줄링, DMA와 DDR 사용량, 소프트웨어 큐가 후보입니다. 에러 로그가 없어도 큐는 길어질 수 있으므로 단독·동시 조건에서 타임아웃과 큐의 대기 지점을 함께 봅니다.

PCIe 엔드포인트에서 데이터가 메모리로 옮겨지는 흐름은 [PCIe와 DMA, 캐시](04-PCIe와DMA및캐시_pcie-dma-cache.md)에서 이어서 살펴봅니다.

## English summary

This note traces an Ethernet request across the PHY, MAC, IP stack, and application. The byte budget gives a theoretical Ethernet payload ceiling, while counters and request records locate losses or delays. An idle, PCIe-only, Ethernet-only, and concurrent matrix separates shared-resource effects from link errors.
