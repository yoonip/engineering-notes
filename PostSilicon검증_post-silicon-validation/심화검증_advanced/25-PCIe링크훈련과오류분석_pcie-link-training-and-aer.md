# PCIe 링크 훈련과 오류 분석 | PCIe Link Training and Error Analysis

[Post-Silicon 검증 목차](../README.md) · [SoC와 인터페이스](../기초와실무_core/05-SoC와인터페이스_soc-and-interfaces.md) · [PCIe·DMA·캐시 실습](../04-PCIe와DMA및캐시_pcie-dma-cache.md)

PCIe 장치가 목록에 나타나는지, 링크가 기대한 폭과 속도로 동작하는지, 전송한 데이터가 맞는지는 각기 다른 질문입니다. 장치가 정상 인식된 상태에서 레인 수가 줄어 처리량만 낮아질 수도 있습니다. 반대로 링크가 기대한 대로 보이더라도 DMA 엔진이 제시간에 완료되지 않을 수 있습니다.

## 링크 훈련에서 어디까지 진행됐는지 읽기

LTSSM(Link Training and Status State Machine)은 두 포트가 수신기를 발견하고 레인과 속도를 정한 뒤 데이터를 교환할 수 있도록 상태를 관리합니다. 아래 그림은 진단 입문에 필요한 상태만 골라 그렸습니다. 속도 변경, 절전, 오류 복구에 따라 실제 전이에는 더 많은 경로와 하위 상태가 있습니다.

```mermaid
flowchart LR
    D["Detect<br/>상대 수신기 감지"] --> P["Polling<br/>훈련 시퀀스 교환"]
    P --> C["Configuration<br/>레인과 링크 폭 구성"]
    C --> L["L0<br/>정상 전송 상태"]
    L -->|"속도 변경이나 재훈련 조건"| R["Recovery<br/>재잠금·속도 변경·필요한 등화"]
    R -->|"조건을 충족한 전이의 예"| L
```

| 마지막에 본 상태 | 관측의 의미 | 다음으로 대조할 값 |
| --- | --- | --- |
| Detect를 반복합니다. | 상대 수신기를 발견하는 단계에 머뭅니다. | 전원·리셋 상태, 제품의 기준 클록 구성, 커넥터와 레인별 수신기 감지 |
| Polling 또는 Configuration을 반복합니다. | 훈련 시퀀스 교환이나 링크 폭 구성에서 진행하지 못합니다. | 양단의 지원 폭과 기판의 실제 레인 연결, 훈련 시퀀스와 전이 이력 |
| 낮은 속도에서 L0에 도달한 뒤 Recovery를 반복합니다. | 정상 운용 진입 후 재훈련·속도 변경 과정이 반복됩니다. | 속도 변경 요청, 해당 세대의 등화 시작·종료, 재훈련 전후 카운터 |
| L0에 안정적으로 있고 장치도 열거됩니다. | 링크와 구성 공간 접근이 관측된 상태입니다. | 장치 드라이버, 요청·완료 번호, 전송 길이와 데이터 일치 |

Polling에서는 TS1/TS2 같은 훈련용 Ordered Set을 사용합니다. 이때 레인 전기 신호와 링크 훈련을 프로토콜 수준에서 읽을 수 있습니다. 등화(equalization)는 전송 경로에서 파형이 약해지거나 번지는 영향을 송수신 설정으로 줄이는 과정입니다. Recovery 진입 한 번은 정상적인 속도 변경에도 나타날 수 있습니다. 반복 횟수와 머문 시간, 어떤 조건에서 나타나는지가 진단에 더 유용합니다. [AMD PG213 v1.3, LTSSM 상태·폭·속도](https://docs.amd.com/r/en-US/pcie4_uscale_plus/Configuration-Status-Interface?contentId=JLIH4SeeTE1hNaxGnF_laQ) · [PCI-SIG, PCIe 5.0 기술 자료의 등화 절](https://pcisig.com/sites/default/files/files/PCI-SIG-Seamless_Transition_to_PCIe_5.0_in_System_Implementations_FINAL.pdf#page=7)

장치가 열거되지 않으면 운영체제에서 해당 Endpoint의 PCI 주소를 조회하기 어렵습니다. 먼저 플랫폼이 제공하는 상태 핀, FPGA IP의 디버그 상태, 프로토콜 분석기의 캡처 등에서 첫 실패를 확인합니다. 지원되는 플랫폼에서는 물리 링크, 데이터 링크 초기화, 구성 공간 열거 순서대로 관측을 모읍니다. 물리 링크가 올라온 상태와 데이터 링크 초기화가 완료된 상태가 따로 노출되는 구현도 있습니다. [AMD PG213 v1.3, Physical Link Status](https://docs.amd.com/r/en-US/pg213-pcie4-ultrascale-plus/Configuration-Status-Interface)

## 주소, 패킷, 애플리케이션 완료를 구별하기

| 관측 구간 | 무엇을 보는가 | 흔한 오해 |
| --- | --- | --- |
| 물리 계층 | 링크 폭·속도와 훈련, 신호 여유, 재훈련 | 협상된 링크 폭이 줄었다고 해서 어느 핀이 불량인지 바로 알 수는 없습니다. |
| 데이터 링크 계층 | 인접 포트 사이의 TLP 전달, 링크 오류 검사와 재전송 | 링크의 확인 응답이 왔다고 애플리케이션이 일을 마친 것은 아닙니다. |
| 트랜잭션 계층 | 메모리 읽기·쓰기 요청, 읽기 응답 Completion, 요청 태그 | Completion의 Requester ID와 Tag를 시험 프로그램의 요청 ID에 연결해 기록합니다. |
| 장치·드라이버 | DMA 디스크립터 처리, 장치 완료, 인터럽트와 버퍼 | 드라이버 제한 시간 만료가 PCIe Completion Timeout과 같은 사건이라는 보장은 없습니다. |
| 응용·판정 | 기대값과 실제값, 무결성, 지연과 처리량 | 링크 상태가 정상이어도 버퍼를 잘못 비교할 수 있습니다. |

PCIe 3.0의 일반적인 패킷 경로에서 TLP(Transaction Layer Packet)는 메모리 읽기나 쓰기 같은 트랜잭션을 싣습니다. DLLP(Data Link Layer Packet)는 인접 포트 사이의 확인 응답이나 흐름 제어에 사용됩니다. 데이터 링크 계층의 LCRC는 해당 링크에서 TLP 손상을 검출하는 데 사용됩니다. 데이터 링크에서의 재전송, 읽기 Completion 반환, 장치가 DMA를 완료했다는 상태, 응용이 바이트를 검증한 결과를 각각 기록합니다. [AMD WP350, PCIe 성능과 Data Link 계층](https://docs.amd.com/api/khub/documents/4uw~7uS2eK5x7lKbNdxWlw/content#page=6) · [AMD PG054, LCRC·재전송과 Completion Timeout](https://docs.amd.com/api/khub/documents/1nfXeFNnGpA0ywyykvWHWQ/content#page=133)

## Linux에서 링크와 AER 읽기

`LnkCap`은 해당 포트의 능력을, `LnkSta`는 조회 시점의 링크 상태를 보여줍니다. 커넥터 길이와 실제 연결된 레인 수는 다를 수 있으므로 허용 구성은 메인보드·라이저·스위치 문서에서 함께 확인합니다. 중간 스위치가 있으면 Endpoint 바로 위 포트와 상위 링크가 각각 다른 속도·폭으로 동작할 수 있습니다. 먼저 계층을 확인한 뒤 각 포트를 구분합니다. [pciutils의 lspci 매뉴얼](https://man7.org/linux/man-pages/man8/lspci.8.html) · [Linux 6.18 PCI sysfs 구현](https://github.com/torvalds/linux/blob/v6.18/drivers/pci/pci-sysfs.c)

```bash
lspci -D -t                    # 버스와 포트 계층을 확인합니다.
bdf='0000:04:00.0'              # 예시 PCI 주소입니다. 조사할 포트의 주소로 바꿉니다.
lspci -D -s "$bdf" -vv          # 지정한 포트의 LnkCap·LnkSta 등 상세 정보를 봅니다.
dev="/sys/bus/pci/devices/$bdf" # 같은 포트의 Linux 시스템 파일 경로입니다.
cat "$dev/current_link_speed" "$dev/current_link_width" # 조회한 시점의 링크 속도와 폭입니다.
cat "$dev/aer_dev_correctable"  # 해당 포트가 관측한 정정 가능 오류를 확인합니다.
```

위 명령은 정보를 조회합니다. 링크 상태를 읽는 동작이 런타임 전원 관리 상태에 영향을 줄 수 있으므로, 절전 복귀 지연을 잴 때에는 상태 파일을 계속 조회하는 시험과 별도 캡처를 구분합니다. 지원·권한에 따라 표시되지 않는 항목은 미확인으로 적습니다.

AER(Advanced Error Reporting)의 정정 가능 오류에는 수신 오류, Bad TLP·Bad DLLP, 재전송 시간 초과 등이 있습니다. 해당 오류는 링크에서 복구될 수 있으며, 반복되면 지연 증가와 함께 조사할 단서가 됩니다. 정정 불가 오류 중 Non-Fatal은 해당 트랜잭션, Fatal은 링크의 신뢰성에 영향을 줍니다. 각 항목이 보고된 계층과 포트, 시각을 먼저 확인합니다. AER는 PCIe 계층의 오류를 다룹니다. DMA 엔진 자체나 응용 데이터의 불일치는 별도 로그와 시험을 봅니다. [Linux 6.18 AER 드라이버 안내](https://docs.kernel.org/6.18/PCI/pcieaer-howto.html) · [Linux AER 카운터 ABI](https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-bus-pci-devices-aer)

포트의 `aer_dev_correctable`은 그 장치가 본 오류를 셉니다. Endpoint가 0을 보고해도 실제 오류를 바로 위 포트에서만 관측했을 수 있습니다. `aer_rootport_total_err_cor`은 Root Port가 보고받은 정정 가능 오류 메시지의 수입니다. 한 메시지에 여러 오류가 실릴 수 있으므로 메시지 수와 오류 종류별 카운터의 합을 같다고 보지 않습니다. 커널 로그는 반복 메시지를 제한할 수 있습니다. 같은 부팅·같은 카운터 수명의 시작값과 종료값을 빼고 실제 링크와 오류 보고의 지원·활성 상태를 확인합니다. [Linux AER 카운터 ABI](https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-bus-pci-devices-aer) · [Linux 6.18 AER의 메시지 제한](https://docs.kernel.org/6.18/PCI/pcieaer-howto.html)

## 가상 비교 시험 · 같은 장치가 x8과 x4로 연결될 때

PCIe 3.0은 레인당 8.0 GT/s와 128b/130b 인코딩을 사용합니다. 한 방향에서 인코딩만 반영한 상한은 `8.0 × 128 ÷ 130 ÷ 8 ≈ 0.985 GB/s`입니다. x8의 상한은 약 7.88 GB/s, x4는 약 3.94 GB/s입니다. 이 값에는 패킷·흐름 제어·장치와 호스트 병목이 포함되지 않습니다. 시험에서 단위와 방향을 고정합니다. [PCI-SIG, PCIe 3.0 전송률과 인코딩](https://pcisig.com/how-does-pcie-30-8gts-double-pcie-20-5gts-bit-rate)

아래 값은 진단을 연습하기 위한 가상 기록입니다. 같은 Endpoint·드라이버·전송 방향·요청 크기·큐 깊이를 사용합니다. 각 구성에서 10초 부하를 세 차례 반복했고, 오류 증가량과 처리량은 해당 반복의 범위로 표시했습니다. 직결과 라이저 경유 모두 전기적으로 x8을 지원하는 것으로 문서에서 확인했다고 가정합니다.

| 구성 | 부하 중 링크 | 바로 위 포트의 Receiver Error 증가량 | 평균 페이로드 처리량의 범위 |
| --- | --- | --- | --- |
| 직결 | Gen3 x8 | 0건/10초 | 6.3~6.5 GB/s |
| 라이저 A 경유 | Gen3 x4 | 18~24건/10초 | 3.0~3.1 GB/s |
| 같은 장치와 슬롯에 라이저 B 경유 | Gen3 x8 | 0건/10초 | 6.2~6.5 GB/s |

라이저 A 경로에서 링크 폭 저하와 수신 오류가 함께 반복됐습니다. x4 상한이 줄어든 것은 처리량 차이의 일부를 설명합니다. 링크 폭과 오류 수만으로 어느 레인이나 부품이 원인인지 확정할 수는 없습니다. 다음 시험에서는 A와 B를 바꿔 끼우는 순서를 섞고, 전원 인가 시 트레이닝 결과와 부하 중 카운터를 분리합니다. 라이저와 커넥터의 접촉, 재훈련 시점과 지원되는 레인별 진단값을 대조합니다. 필요하면 같은 토폴로지의 반대쪽 포트에서 측정합니다.

반대로 링크가 계속 Gen3 x8이고 AER 증가량이 0인데 장치 DMA가 멈춘다면, 먼저 요청·완료 ID, 요청 길이·주소, 장치 큐와 인터럽트 타임라인을 봅니다. 링크 검증, 장치 상태, 응용 데이터 판정에 각각 독립된 증거가 필요합니다.

## 확인 문제

Gen2 x8과 Gen3 x4의 인코딩 반영 상한은 각각 4.00 GB/s와 약 3.94 GB/s입니다. 처리량이 3 GB/s 근처라는 사실만으로 어떤 상태인지 구별할 수 없습니다. 각 포트의 폭과 속도, 해당 시간의 링크 오류, 응용 처리량을 함께 기록합니다.

## English summary

This chapter explains how to read PCIe link training, negotiated width and speed, and AER counters by port. A worked example separates a degraded link from device-level DMA and application-level correctness failures.
