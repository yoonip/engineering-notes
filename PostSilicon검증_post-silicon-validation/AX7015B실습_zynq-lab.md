# AX7015B와 Ubuntu 보드 실습 | AX7015B and Ubuntu Lab

[Post-Silicon 검증의 공통 학습 과정](README.md)

제작된 칩이나 보드에서 요구사항이 실제로 지켜지는지 확인하는 방법을 공부합니다. x86-64 Ubuntu 호스트와 Cortex-A9 기반 Zynq-7000 보드를 예로 들어 부팅, 장치 인식, 데이터 이동, 응용 결과 확인을 차례로 따라갑니다. AX7015B는 PS(Processing System)와 PL(Programmable Logic)을 함께 관찰할 수 있는 학습 장비입니다. 양산 칩에서 다루는 전압·온도별 특성 평가, 생산 검사, 출시 판정은 [검증 계획](06-검증계획과실패분석_validation-methodology.md)에서 별도로 소개합니다.

[AX7015B의 첫 DMA 왕복](../프로젝트_projects/ax7015b-post-silicon-validation/README.md)에서는 실제로 전달된 256바이트를 비교합니다. [AXI 쓰기 대기 시간](../프로젝트_projects/ax7015b-fpga-soc-lab/README.md)에서는 주소를 기다리는 동안에도 데이터가 전진한 경우를 회로와 실행 기록으로 확인합니다.

[부분 재구성](../프로젝트_projects/ax7015b-dfx-frame-accounting/README.md)에서는 연산 회로를 교체할 때 처리한 프레임과 버린 프레임을 대조합니다. [HDMI 루프백](../프로젝트_projects/ax7015b-hdmi-loopback/README.md)에서는 수신 화소가 정확해도 화면이 멈출 수 있는 이유를 살펴봅니다. [영상과 이더넷의 통합 시험](../프로젝트_projects/ax7015b-hdmi-udp-frame/README.md)에서는 한 프레임의 색상 표본을 보드가 돌려준 응답에서 복원합니다.

## 보드와 호스트에서 보는 것

```mermaid
flowchart LR
  H["x86-64 Ubuntu 호스트<br/>검증 프로그램·커널 드라이버"]
  PL["Zynq PL<br/>예시 PCIe Endpoint·DMA"]
  PS["Zynq PS<br/>Cortex-A9·DDR 제어기"]
  H <-->|PCIe| PL
  PL <-->|AXI| PS
  H <-->|이더넷| PS
  U["디버그 PC<br/>UART 로그·JTAG 디버거"]
  U -->|UART·JTAG| PS
```

학습용 구성입니다. PCIe와 DMA는 해당 Endpoint가 구현된 비트스트림과 호스트 드라이버를 전제로 합니다. JTAG는 PS뿐 아니라 보드 구성에 따라 PL 다운로드와 디버깅에도 사용합니다. PS와 PL 사이에 트래픽이 지나가는 포트와 DDR 주소는 설계에서 확인합니다. [ALINX AX7015B 예제 저장소](https://github.com/alinxalinx/AX7015B_2023.1) · [AMD Zynq-7000 기술 참조 설명서](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM)

![중앙에 Xilinx Zynq 칩이 보이고 가장자리에 여러 커넥터가 배치된 ZedBoard 실물](그림과사진_figures/zedboard-photo-cc0.jpg)

위 사진은 Digilent ZedBoard입니다. 중앙의 Zynq 패키지와 주변 커넥터가 한 기판에 놓이는 모습을 보실 수 있습니다. AX7015B의 실물 사진, 커넥터 배치와 PCIe 확장 기판은 ALINX 사용자 매뉴얼에서 확인합니다. ZedBoard 사진은 Thomas Springer(Ordercrazy)의 원본을 크기만 조정했습니다. [ZedBoard 사진 원본](https://commons.wikimedia.org/wiki/File:Embedded_World_2014_Xilinx_ZedBoard_Developer_Board.jpg) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) · [ALINX AX7015B 사용자 매뉴얼](https://ax7015b-20231-v101.readthedocs.io/zh-cn/latest/AX7015B_UserManual_CN/AX7015B_UserManual.html) · [ALINX 제품 안내](https://www.alinx.com/public/upload/file/2023_FPGA_Product_Manual.pdf#page=18)

## 학습 순서

| 순서 | 주제 | 읽고 나서 해볼 일 |
| --- | --- | --- |
| 1 | [컴퓨터 구조와 메모리](01-컴퓨터구조와메모리_computer-architecture.md) | CPU와 ISA, 캐시와 DDR, 가상·물리·DMA 주소를 한 장에 그립니다. |
| 2 | [Linux 커널과 드라이버](02-리눅스커널과드라이버_linux-kernel-drivers.md) | 시스템 호출부터 드라이버까지 따라가고 `/proc`, `/sys`, `/dev`에서 확인할 항목을 고릅니다. |
| 3 | [보드 부팅과 디버깅](03-보드부팅과디버깅_board-bringup.md) | 전원·리셋부터 첫 UART 로그까지 단계별 증거를 정리합니다. JTAG와 UART의 역할을 설명합니다. |
| 4 | [PCIe·DMA·캐시와 데이터 가시성](04-PCIe와DMA및캐시_pcie-dma-cache.md) | 장치 열거, DMA 완료, 수신 데이터 일치를 각각 시험합니다. |
| 5 | [이더넷과 동시 부하](05-이더넷과동시부하_ethernet-concurrent-load.md) | 링크·드라이버·소켓·응용의 카운터를 대조해 지연과 누락이 생긴 구간을 좁힙니다. |
| 6 | [검증 계획과 실패 분석](06-검증계획과실패분석_validation-methodology.md) | 요구사항·입력·예상 상태·판정 기준을 한 줄씩 대응시킵니다. |
| 7 | [성능과 AI 결과 검증](07-성능과AI결과검증_performance-and-model-validation.md) | 처리량과 꼬리 지연을 계산하고, 기준 구현 일치율과 라벨 기반 정확도를 따로 계산합니다. |
| 8 | [Linux 실습과 기술 면접 연습](08-리눅스실습과면접연습_linux-lab-and-interview.md) | 읽기 전용 관측과 C 비트 연산을 연습하고, 실패 사례를 90초로 설명합니다. |

처음이라면 1~3장에서 시스템 지도를 그린 뒤 4~5장에서 데이터 경로를 따라가 보세요. 그다음 6~8장에서 같은 요청 ID를 기준으로 입력·출력·시간·판정을 묶어 기록하면, 읽은 내용을 스스로 설명하는 연습까지 할 수 있습니다.

[현장 계측과 검증](../현장계측과검증_measurement-validation/README.md) · [설계와 검증 사례](../설계와검증사례_engineering-cases/README.md) · [전체 목차](../분야별목차_CATALOG.md)
