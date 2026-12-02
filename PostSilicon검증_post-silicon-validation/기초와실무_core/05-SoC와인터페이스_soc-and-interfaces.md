# SoC 데이터 경로와 장치 인터페이스 | SoC Data Paths and Device Interfaces

[학습 목차](../README.md)

컴퓨터의 CPU, 메모리, 주변장치는 인터페이스를 통해 데이터와 제어 정보를 교환합니다. 요청이 실패했을 때는 명령이 어느 경로로 전달됐고, 데이터는 어느 경로를 통해 이동했으며, 완료 여부는 어디에서 확인했는지 따로 그려 봅니다. 같은 칩에서도 이 세 경로는 서로 다를 수 있습니다.

## SoC 안에서 명령과 데이터가 움직이는 방식

SoC(System on Chip)는 프로세서, 메모리 제어기, 인터페이스, 가속기처럼 시스템을 이루는 여러 기능을 한 칩에 통합합니다. CPU가 메모리 주소로 장치 레지스터를 읽거나 쓰는 방식을 MMIO라고 합니다. DMA를 사용하면 CPU가 전송할 버퍼와 길이 등을 준비하고 전송 엔진이 데이터를 옮깁니다. 장치가 처리를 끝내면 완료 큐나 상태 레지스터에 기록하고, 설계에 따라 인터럽트로 알립니다.

```mermaid
flowchart LR
  sw["CPU에서 실행하는 드라이버"]
  bus["SoC 인터커넥트"]
  dev["장치 제어부와 DMA 엔진"]
  ram["메모리 제어기와 RAM"]
  irq["인터럽트 제어기"]
  sw -->|"MMIO 제어 요청"| bus
  bus --> dev
  dev -->|"DMA 읽기·쓰기"| bus
  bus <--> ram
  dev -->|"완료 또는 오류 알림"| irq
  irq --> sw
```

그림은 인터럽트를 사용하는 개념적인 시스템입니다. 프로그램의 CPU 가상 주소, 시스템 물리 주소, 장치에 전달하는 DMA 주소는 유효한 범위와 변환 규칙이 다릅니다. DMA 엔진은 운영체제나 플랫폼이 장치에 사용하도록 반환한 주소를 써야 합니다. 완료를 확인한 뒤에도 버퍼 소유권과 캐시 동기화 규칙을 적용해야 결과를 읽을 수 있는 구성이 있습니다. [Linux MMIO 접근](https://docs.kernel.org/driver-api/device-io.html) · [Linux DMA 주소와 매핑](https://docs.kernel.org/core-api/dma-api-howto.html)

| 인터페이스 | 하는 일 | 확인할 정보 |
| --- | --- | --- |
| AMBA APB | 레지스터 접근처럼 단순한 주변장치 트랜잭션에 쓰입니다. | 주소·선택·대기 상태, 장치가 쓰기를 받아들이는 시점을 확인합니다. |
| AMBA AXI | 주소, 데이터, 응답의 채널을 나눠 메모리나 장치에 접근합니다. | 주소 범위, 버스트 길이, 준비·유효 신호, 오류 응답을 맞춰 봅니다. |
| AMBA CHI | 여러 구성요소가 데이터 일관성을 유지하며 통신하는 데 쓰이는 인터페이스입니다. | 요청의 주소와 종류, 일관성 트랜잭션과 그 응답을 시스템 토폴로지와 연결합니다. |
| NoC(Network-on-Chip) | 칩 내부의 여러 요청자와 대상을 연결하는 네트워크입니다. 구현에 따라 라우팅, 큐, 대역폭 보장 기능을 제공합니다. | 목적지 경로, 혼잡·대기열, 중재 정책, 동시 부하에서의 서비스 지연을 봅니다. |

NoC는 칩 내부의 연결 구조를, AXI·CHI 등은 그 연결에서 지켜야 할 인터페이스 규칙을 설명합니다. 중재는 여러 요청이 같은 경로를 쓰려 할 때 어느 요청에 전송 기회를 먼저 줄지 정하는 일입니다. 파형에서 `VALID=1`인 사이클이 연속으로 보일 때는 같은 채널의 `READY`와 동시에 1이 된 샘플링 시점에서 전송 단위가 수락됐는지 판단합니다. [Arm AMBA 규격 목록](https://www.arm.com/architecture/system-architectures/amba/amba-specifications) · [Arm AXI 핸드셰이크](https://documentation-service.arm.com/static/6800e9e95b1a8c5a27aa1a59#page=20)

## 칩이나 시스템 사이에서 쓰는 인터페이스

| 인터페이스 | 대표 용도 | 문제를 좁힐 때 구분하는 지점 |
| --- | --- | --- |
| PCIe | 호스트와 엔드포인트 사이의 고속 연결입니다. 구성 공간에서 기능을 열거하고, BAR를 통해 자원을 노출하며, MSI/MSI-X 같은 인터럽트 방식을 사용할 수 있습니다. | 링크 속도·레인 수 → 장치 열거 → 자원 배정·드라이버 → DMA 요청·완료·내용을 확인합니다. |
| CXL | PCIe 기반의 물리 계층을 활용해 장치 발견과 I/O, 일관성 있는 캐시 접근, 장치 연결 메모리 접근을 유형에 맞게 제공합니다. | CXL.io, CXL.cache, CXL.mem 중 대상이 지원하고 활성화한 기능, 펌웨어의 자원 기술, 호스트 주소 매핑을 확인합니다. |
| USB | 호스트가 연결 장치를 열거하고, 장치가 공개한 엔드포인트로 자료를 주고받습니다. | 물리 연결·속도, 구성·인터페이스 선택, 엔드포인트 종류와 전송 결과를 확인합니다. |
| Ethernet | MAC과 PHY를 통해 네트워크 프레임을 보내고 받습니다. 애플리케이션은 그 위의 IP와 전송 계층을 이용하는 경우가 많습니다. | 링크 협상, FCS·드롭 카운터, 주소·라우팅, 소켓의 요청·응답 ID를 같은 시간 범위에서 확인합니다. |
| NVMe | 저장장치 명령과 완료 큐를 정의합니다. 로컬 SSD에서는 PCIe가 흔하며 NVMe over Fabrics와 같은 다른 전송 방식도 있습니다. | 컨트롤러 준비, 큐의 제출·완료 및 실패 상태, 저장·재부팅 뒤 데이터 지속성을 따로 확인합니다. |

PCIe가 열거되면 호스트가 장치의 구성 공간을 읽고 식별했다고 결론 내릴 수 있습니다. 그다음에 BAR의 자원, DMA 채널, 인터럽트 경로, 응용의 데이터 일치까지 각각 확인합니다. AER는 PCIe 계층이 보고한 오류를 해석하는 데 쓰입니다. AER를 지원하고 활성화한 시스템에서 카운터에 변화가 없더라도, 응용 데이터나 드라이버 로직까지 확인하려면 별도의 검사가 필요합니다. [Linux PCI 드라이버 안내](https://docs.kernel.org/PCI/pci.html) · [Linux PCIe AER](https://docs.kernel.org/PCI/pcieaer-howto.html) · [CXL Consortium 규격](https://computeexpresslink.org/cxl-specification/) · [Linux CXL 안내](https://docs.kernel.org/driver-api/cxl/index.html) · [USB-IF 문서](https://www.usb.org/documents) · [Linux 네트워크 통계](https://docs.kernel.org/networking/statistics.html) · [NVM Express 규격](https://nvmexpress.org/specifications/)

## 보드 제어와 상태 확인에 쓰는 인터페이스

| 인터페이스 | 보내는 방식 | 먼저 확인할 사항 |
| --- | --- | --- |
| UART | 별도의 데이터 클록선 없이 한쪽이 전송한 시작·데이터·정지 비트 등을 수신 쪽이 정해진 속도로 해석합니다. | 양쪽 baud rate, 프레임 설정, 전압 레벨, TX·RX와 접지 연결을 봅니다. |
| SPI | 컨트롤러가 클록과 칩 선택 신호를 관리하며, 선택된 장치와 데이터를 교환합니다. | CPOL·CPHA, 칩 선택 유지 조건, 명령·더미·응답의 순서, 연결 전압을 확인합니다. |
| I²C | 주소를 가진 여러 장치가 SDA와 SCL을 공유합니다. 표준적인 연결에서는 풀업과 오픈드레인 동작을 사용합니다. | 주소 표기, ACK/NACK, repeated START, 클록 스트레칭과 버스 유휴 상태를 확인합니다. |
| I3C | I²C와 비슷한 두 신호선 구조에서 동적 주소 할당과 인밴드 인터럽트 등의 기능을 제공합니다. | 정적·동적 주소와 호환 모드, 컨트롤러와 대상 장치가 지원하는 기능을 확인합니다. |
| CAN | 여러 노드가 같은 버스를 사용하면서 식별자 기반으로 전송 순서를 중재합니다. | 종단, 비트 타이밍, 오류 카운터, 송신 성공과 응용의 수신 여부를 구분합니다. |

예를 들어 I²C 장치가 주소에서 ACK를 보냈다면 그 시점에 장치가 그 주소를 수락했다고 볼 수 있습니다. 데이터를 올바르게 읽었는지는 레지스터 주소 전송, repeated START와 읽기 요청, 수신 길이와 내용까지 확인해야 합니다. SPI는 동작 모드가 틀려도 설정 읽기 결과만 보면 전원이나 배선 고장과 비슷하게 보일 수 있습니다. 파형에서 표본을 읽는 에지와 실제 데이터 변화 시점을 비교합니다. [Linux I²C 프로토콜](https://docs.kernel.org/i2c/i2c-protocol.html) · [Linux SPI 안내](https://docs.kernel.org/driver-api/spi.html) · [MIPI I3C](https://www.mipi.org/specifications/i3c-sensor-specification) · [Linux SocketCAN](https://docs.kernel.org/networking/can.html)

## 계산 연습 · 링크는 빠른데 완료율이 낮은 경우

가상의 PCIe Gen3 x4 링크에서 1레인당 8 GT/s와 128b/130b 인코딩을 적용합니다. 한 방향의 인코딩 반영 이론 상한은 `8 × 4 × 128/130 ÷ 8 ≈ 3.94 GB/s`입니다. 첫 8은 레인당 전송률이고 마지막 8은 비트를 바이트로 환산하는 값입니다. 실제 응용의 데이터율은 패킷 헤더, 흐름 제어, 크레딧, 플랫폼과 프로토콜의 동작에 따라 달라집니다. [PCI-SIG 세대별 전송률](https://pcisig.com/what-bit-rates-does-pcie-50-specification-support-and-how-does-it-compare-prior-pcie-generations) · [AMD PCIe 인코딩과 대역폭 비교](https://docs.amd.com/api/khub/documents/8OZSA2V1b1LLU2rRCDVGQw/content#page=2)

2초 동안 32,768바이트짜리 요청 10,000건 중 8,000건이 성공했다면 애플리케이션 유효 처리량은 `8,000 × 32,768 ÷ 2 = 131,072,000 B/s`, 즉 131.072 MB/s입니다. 두 수치의 거리를 보고 링크 장애라고 판단하기 전에 다음 구간을 대조합니다.

1. 링크가 상한 계산에 사용한 속도와 레인 수로 협상됐는지 확인합니다.
2. 목표 10,000건 중 실제 제출 수와 미제출 수를 구분합니다. 장치 앞의 큐를 기다린 건이 있는지 확인합니다.
3. 제출 수를 정상 완료·오류·기한 초과로 나누고 같은 요청 ID의 데이터와 시간 기록을 연결합니다.
4. 페이로드 길이와 동시 요청 수를 한 가지씩 바꾸고 링크·큐·CPU 관련 지표의 차이를 비교합니다.

이 계산에서 링크의 상한과 성공한 응용 데이터의 처리량은 다른 계층의 수치입니다. 데이터 전송 규약과 캐시 문제는 [PCIe·DMA·캐시 사례](../04-PCIe와DMA및캐시_pcie-dma-cache.md)로, 단독 부하와 동시 부하의 카운터 비교는 [이더넷과 PCIe 동시 부하 사례](../05-이더넷과동시부하_ethernet-concurrent-load.md)로 이어집니다.

## English summary

Follow control writes, DMA data, and completion events independently through a SoC. Compare internal fabrics and external interfaces, then distinguish link bandwidth from the amount of verified application data completed in a measurement window.
