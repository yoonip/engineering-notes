# PCIe·DMA·캐시와 데이터 가시성 | PCIe, DMA, and Cache Visibility

[학습 순서](README.md) · [컴퓨터 구조와 메모리](01-컴퓨터구조와메모리_computer-architecture.md) · [Linux 커널과 드라이버](02-리눅스커널과드라이버_linux-kernel-drivers.md)

Ubuntu에서 FPGA 보드로 버퍼를 보내고 돌려받는 시험을 생각해 보겠습니다. 호스트가 새 값을 보냈다는 기록, DDR에서 새 값이 보인다는 기록, 보드 CPU가 새 값을 읽었다는 기록은 서로 다른 지점의 관측입니다. 어느 기록을 얻었는지 정확히 말할 수 있어야 오류를 좁힐 수 있습니다.

## 한 요청이 지나가는 길

```mermaid
flowchart LR
  A["Ubuntu 검증 프로그램<br/>요청 ID와 예상 데이터"] --> B["호스트 PCI 드라이버<br/>버퍼 매핑과 디스크립터"]
  B --> C["PCIe Root Complex"]
  C <-->|"PCIe 링크"| D["Endpoint / DMA IP"]
  D <-->|"보드 내부 AXI 경로"| E["보드 DDR"]
  E <-->|"메모리 읽기·쓰기"| F["보드 CPU·L1·L2"]
  D -.->|"완료 상태 또는 인터럽트"| B
```

그림은 학습용 데이터 경로입니다. 설치한 비트스트림이 실제로 보드 DDR과 연결되는지는 Vivado 블록 설계, 주소표, IP 설정에서 확인합니다. AX7015B에는 PCIe를 구성할 수 있는 보드 기능과 Zynq PS·PL이 있습니다. DMA 방향·주소 범위·사용자 인터페이스는 보드 이름만으로 결정되지 않습니다. [ALINX AX7015B 예제](https://github.com/alinxalinx/AX7015B_2023.1), [AMD XDMA 제품 가이드](https://docs.amd.com/r/en-US/pg195-pcie-dma), [Zynq-7000 PS·PL 인터페이스](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/PS-PL-Interfaces)

| 용어 | 뜻 | 확인할 근거 |
| --- | --- | --- |
| Root Complex·Endpoint | 호스트가 PCIe 계층을 구성하고, Endpoint가 그 계층에 장치 기능을 제공합니다. | `lspci -Dnn`의 BDF와 장치 ID |
| BDF | 도메인까지 포함하면 `domain:bus:device.function`으로 PCI 기능을 찾습니다. | 같은 부팅에서 드라이버와 로그를 묶는 키 |
| BAR | 장치가 요구한 I/O 또는 메모리 영역을 열거 과정에서 시스템이 배치합니다. 제어 레지스터나 장치 메모리 창이 될 수 있습니다. | 장치의 BAR 정의와 호스트 리소스 |
| DMA | 장치가 전송 엔진을 사용해 데이터를 옮깁니다. CPU는 버퍼 준비, 제출, 완료 처리에 관여합니다. | 입력 길이, 방향, 완료 상태, 수신 데이터 |
| 디스크립터 | DMA 엔진이 읽는 작업 항목입니다. 주소·길이·제어·상태 필드의 배치는 IP마다 다릅니다. | IP 명세, 링 상태, 제출·완료 번호 |
| H2C·C2H | 각각 호스트에서 카드로, 카드에서 호스트로 향하는 전송입니다. AXI 주소 방식과 스트림 방식의 장치 쪽 끝은 다를 수 있습니다. | 두 방향의 데이터 비교와 완료 기록 |

BAR 표시가 보인다는 것은 리소스가 열거됐다는 근거입니다. DMA 채널 개설, 복사 성공, 정확한 응용 결과는 각 단계에서 확인합니다. 호스트 CPU 가상 주소, 호스트 물리 주소, 장치가 사용하는 DMA 주소, FPGA 내부 AXI 주소를 한 개의 숫자로 취급하면 IOMMU나 주소 변환이 있는 구성에서 잘못된 결론을 내리기 쉽습니다. 드라이버는 Linux DMA API가 반환한 주소를 사용합니다. [Linux PCI 드라이버 안내](https://docs.kernel.org/PCI/pci.html), [Linux DMA 매핑 안내](https://docs.kernel.org/core-api/dma-api-howto.html)

## 보드 안에서 쓰는 AXI

AXI는 SoC 내부의 회로가 주소·데이터·응답을 교환하는 인터페이스입니다. XDMA의 보드 쪽 데이터 경로를 읽을 때는 주소로 대상을 고르는 AXI4 Memory-Mapped와 데이터가 순서대로 흐르는 AXI4-Stream을 구분합니다. 제어 레지스터에는 간단한 주소 기반 인터페이스인 AXI4-Lite를 사용하는 설계가 있습니다.

| 인터페이스 | 볼 수 있는 신호 | 파형에서 확인할 것 |
| --- | --- | --- |
| AXI4 Memory-Mapped | 읽기 주소 `AR`, 읽기 데이터 `R`, 쓰기 주소 `AW`, 쓰기 데이터 `W`, 쓰기 응답 `B` 채널 | 주소와 데이터가 받아들여진 클록, 오류 응답, 실제 주소와 전송 길이 |
| AXI4-Stream | `TVALID`, `TREADY`, `TDATA`, 구현에 따라 `TLAST` 등 | 데이터가 옮겨진 클록, 수신 측이 멈춘 구간, 경계 표시와 계약상 길이의 일치 |

같은 클록에서 `VALID`와 `READY`가 모두 1인 상승 에지에 그 채널의 한 단위가 전송됩니다. 보내는 쪽은 `READY`를 기다려야만 `VALID`를 올리는 구조로 만들면 안 됩니다. 데이터를 제시했다면 상대가 받아들일 때까지 그 데이터를 유지합니다. 예를 들어 `VALID`가 세 클록 동안 1이고 `READY`가 차례로 0, 0, 1이면 전송은 한 번입니다. 논리 분석기에서 `VALID`가 켜진 클록만 세면 세 번으로 잘못 셀 수 있습니다. [Arm AXI 소개, 핸드셰이크 타이밍](https://documentation-service.arm.com/static/6800e9e95b1a8c5a27aa1a59#page=20) · [AMD XDMA 제품 가이드](https://docs.amd.com/r/en-US/pg195-pcie-dma)

ALINX의 DMA 루프백 예제는 보드 내부에서 메모리→스트림(MM2S)과 스트림→메모리(S2MM)를 연결합니다. 이 경로부터 확인하면 PS·PL 사이의 버퍼 전송을 먼저 관찰할 수 있습니다. 별도 호스트에서 PCIe를 통해 전송하는 시험에는 Endpoint의 열거, 호스트 드라이버와 양쪽 주소 범위가 추가됩니다. [ALINX Vitis DMA 루프백](https://ax7015b-20231-v101.readthedocs.io/zh-cn/latest/7015B_S2_RSTdocument_CN/09_DMA%E7%8E%AF%E9%80%9A%E6%B5%8B%E8%AF%95_CN.html) · [ALINX 보드 Linux AXI DMA 실습](https://ax7015b-20231-v101.readthedocs.io/zh-cn/latest/7015B_S4_RSTdocument_CN/15_AXI%20DMA%E8%AF%BB%E5%86%99%E6%B5%8B%E8%AF%95_CN.html)

## 캐시 가시성, 순서, 완료

| 문제 | 실제 질문 | 점검할 항목 |
| --- | --- | --- |
| 캐시 가시성 | 소비자가 새 데이터를 읽을 수 있습니까? | 버퍼 소유권 변경, 매핑 방향, CPU 캐시와 장치 경로의 일관성 |
| 메모리 순서 | 완료나 유효 비트를 읽기 전에 필요한 데이터가 먼저 보입니까? | 디스크립터 공개 순서, 메모리 배리어, 장치 I/O 접근자 |
| 요청 완료 | 확인한 알림이 바로 이 요청의 끝을 뜻합니까? | 요청 ID, 완료 위치, 길이와 장치 상태, 오류·시간 초과 |

스트리밍 매핑을 CPU와 장치가 번갈아 사용할 때에는 드라이버가 방향과 소유권 전이를 지키고, 필요한 곳에서 DMA API 동기화를 사용합니다. 일관 매핑을 사용해도 디스크립터의 주소와 길이를 기록한 뒤 유효 상태를 공개하는 순서는 별도로 보장해야 합니다. `volatile`이 붙은 접근만으로 CPU·장치의 관측 순서나 캐시 유지보수가 해결되지는 않습니다. [Linux DMA 매핑 안내](https://docs.kernel.org/core-api/dma-api-howto.html), [Linux 메모리 배리어 안내](https://docs.kernel.org/core-api/wrappers/memory-barriers.html), [장치 I/O 접근자](https://docs.kernel.org/driver-api/device-io.html)

Zynq에는 PL이 PS 메모리로 접근할 수 있는 HP 경로와 APU 쪽에 일관성을 지원하는 ACP가 있습니다. 어느 경로를 사용하는지와 트랜잭션 속성, CPU의 메모리 매핑 속성까지 확인해야 CPU에 같은 값이 보이는 조건을 설명할 수 있습니다. UG585의 PL310 L2 설명에서 캐시 라인은 32바이트입니다. 이 값으로 호스트 CPU의 캐시 라인 크기를 추정하거나, 캐시 연산을 다른 플랫폼에서 그대로 실행하면 안 됩니다. [AMD PS·PL 인터페이스](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/PS-PL-Interfaces), [AMD L2 캐시 요약](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Summary)

### 같은 버퍼를 서로 다르게 읽는 경우

다음 값은 원리를 설명하는 가상 예시입니다. 보드 CPU가 버퍼의 이전 값을 읽은 뒤, 일관성이 보장되지 않는 경로에서 장치가 해당 DDR 위치를 갱신했다고 가정합니다.

| 관측 | 예시 결과 | 가능한 판단 |
| --- | --- | --- |
| 호스트의 원본 버퍼와 완료 상태 | `0x3C`, 완료 | 제출 값과 전송 완료를 기록합니다. |
| 장치 경로로 DDR 재독출 | `0x3C` | 이 재독출 경로에서 새 값이 보입니다. |
| 보드 CPU가 같은 버퍼를 읽음 | `0x11` | 다른 주소를 읽었는지 확인한 뒤 캐시 가시성을 가설로 둡니다. |
| 동일한 조건에서 올바른 소유권 전이 적용 후 CPU 재독출 | `0x3C` | 소유권·동기화 조건을 바꾼 효과를 확인합니다. 최초 상태로 재시험하면 근거가 더 분명해집니다. |

먼저 같은 오프셋과 길이를 읽는지 확인합니다. 이어 주소 매핑과 데이터 경로를 고정하고 캐시 상태만 바꿔 비교합니다. 캐시 라인 단위 관리에는 버퍼 경계도 중요합니다. 예를 들어 32바이트 경계부터 24바이트를 사용하면 같은 라인의 나머지 8바이트를 다른 객체와 공유할 수 있습니다. 장치와 CPU가 인접 데이터를 독립적으로 수정하는 경우 이러한 공유가 동기화 문제를 만들 수 있으므로 드라이버와 플랫폼의 정렬 요건을 따릅니다.

## 숫자로 보는 링크와 실효 처리량

PCIe Gen2의 5 GT/s에 8b/10b 인코딩 효율을 적용하면 레인당 한 방향은 `5 × 8/10 ÷ 8 = 0.5 GB/s`입니다. ×2라면 각각의 방향에서 인코딩만 적용한 상한은 `1.0 GB/s`입니다. TLP·제어 패킷·전송 크기·호스트 및 장치 대기까지 들어가면 응용 프로그램이 측정하는 처리량은 달라집니다. 예시로 64 MiB가 0.125초에 끝났다면 응용 데이터 처리량은 `512 MiB/s`입니다. 보고서에는 링크 속도·너비, 전송 방향, 블록 크기와 측정 구간을 함께 적습니다. [PCI-SIG의 PCIe 세대별 전송률](https://pcisig.com/what-bit-rates-does-pcie-50-specification-support-and-how-does-it-compare-prior-pcie-generations)

| 증상 | 점검 순서 |
| --- | --- |
| 목록에 장치가 없습니다. | 전원·리셋·링크 훈련, 슬롯·보드 구성을 확인한 뒤 OS에서 열거 여부를 봅니다. |
| 장치는 보이고 전송이 시간 초과됩니다. | 드라이버 바인딩 → DMA 채널 → 제출 번호·길이 → 완료 상태 → IRQ 또는 폴링을 확인합니다. |
| 길이는 맞고 내용이 다릅니다. | 입력·출력의 처음 다른 오프셋, 엔디언, 주소, 버퍼 재사용, 캐시 가시성 순으로 비교합니다. |
| 단독 전송은 맞고 동시 시험에서 느려집니다. | 전송 전 대기, 장치 서비스 구간, 응답 대기를 분리하고 동일한 부하로 다시 측정합니다. |

링크 오류 진단에서 AER 카운터는 PCIe 계층이 기록한 사건을 확인하는 한 가지 근거입니다. AER 증가가 없다는 관측은 응용 데이터의 정확성이나 모든 하드웨어 장애가 없음을 증명하지 않습니다. [Linux PCIe AER 안내](https://docs.kernel.org/PCI/pcieaer-howto.html)

## 말로 답해 보기

- “PCIe가 열거됐는데 DMA가 실패할 수 있나요?” 열거는 구성 공간 접근과 장치 인식의 증거입니다. DMA는 매핑, 디스크립터 제출, 장치의 주소 경로, 완료 통지, 결과 비교가 이어져야 합니다.
- “DDR에서 새 값이 확인됐는데 CPU가 이전 값을 읽으면 무엇을 비교하나요?” 같은 주소·길이와 캐시 속성을 확인하고, 장치 접근 경로와 CPU 접근 경로를 나눠 봅니다. 통제한 조건에서 소유권 전이의 적용 전후를 비교합니다.
- “Gen2 ×2에서 1 GB/s가 반드시 나오나요?” 인코딩을 반영한 한 방향의 계산 상한입니다. 실효값은 전송 크기, 프로토콜 비용, 드라이버와 장치의 대기 시간에 따라 달라집니다.

## English summary

Trace a transfer from the host buffer and DMA descriptor through the PCIe endpoint and board AXI path to DDR and the board CPU. Treat device enumeration, DMA completion, data integrity, cache visibility, ordering, and application throughput as separate checks. The examples use hypothetical observations and distinguish negotiated link capacity from measured payload throughput.
