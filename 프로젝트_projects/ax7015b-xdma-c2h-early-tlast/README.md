# XDMA로 4바이트를 읽었는데 수신 버퍼에 초기값이 남은 이유

[English summary](#english-summary) · [AMD에 제출한 영문 원문](submission/01_AMD_new_post_EN.txt) · [기술 보고서 PDF](submission/02_XDMA_C2H_report.pdf) · [재현 자료 ZIP](submission/03_XDMA_board_free_reproducer.zip) · [실험 분석](analysis.ko.md)

Ubuntu에서 `read()`는 4를 반환했습니다. 그런데 보드에서 읽으려던 값 `20 24 FB EF` 대신 전송 전에 채워 둔 `A5 A5 A5 A5`가 그대로 남았습니다. 같은 시점에 호스트의 PCIe 상위 포트가 `Malformed TLP` 오류를 기록했습니다. PCIe 패킷의 형식이 맞지 않았다는 뜻입니다.

FPGA 안에서 송신 신호를 따라가 보니, 목적지 주소가 끝나는 순간에 패킷 종료 신호 `TLAST`가 올라왔습니다. 내부 송신 경로에서 헤더 16바이트는 모두 전달됐지만 그 뒤에 올 데이터 4바이트는 빠졌습니다. 송신 회로에서 종료 신호와 다음 상태를 결정하는 두 조건을 함께 바꾼 뒤에는 수신 버퍼의 값까지 일치했습니다.

## AMD 엔지니어의 시뮬레이션 재현

[AMD Adaptive Support 원글과 rcousteau (AMD)의 답변](https://adaptivesupport.amd.com/s/question/0D5Pd00002EMRtWKAX/7-series-xdma-42-c2h-early-tlast-on-a-1dw-mwr64-in-the-64bit-tx-path?language=en_US) · PCI-Express (PCIe)

AMD 엔지니어는 시뮬레이션에서 헤더만 담긴 두 번째 전송에 `TLAST`가 올라가는 현상을 재현했습니다. 데이터가 실리는 세 번째 전송에서 종료해야 한다고 설명했습니다. 답변에서 제시한 조건은 다음과 같습니다.

- XDMA의 AXI 데이터 폭이 64 bit
- 목적지 주소의 상위 32 bit가 0이 아닌 4 DW 헤더
- 데이터 길이가 1 DW인 쓰기 요청. 한 DW 안의 일부 byte만 쓰는 경우도 포함

담당자는 `tx_64`의 `TX_DATA`에서 다음 상태와 `s_axis_tx_tlast`를 결정할 때 모두 `req_4dw`를 반영하자 시뮬레이션에서 증상이 사라졌다고 밝혔습니다. 이 수정 후보를 IP 개발팀에 티켓으로 전달했습니다. 답변 시점에 정식 패치 채택 여부와 배포 버전은 확정되지 않았습니다.

실물 FPGA 파형과 아래의 수정 전후 측정은 이 프로젝트에서 얻은 결과입니다. AMD가 별도로 확인한 범위는 시뮬레이션입니다.

![AMD 담당자 rcousteau가 시뮬레이션 재현과 IP 개발팀 티켓 접수를 설명한 원문](images/amd-rcousteau-answer.png)

*2026년 12월 23일 AMD 답변. 12월 26일에 공개 게시물에서 답변 전체를 펼쳐 캡처했습니다. 화면의 ‘3 days ago’는 캡처 시점 기준입니다.*

[최초 제출 화면](images/amd-post-top.png) · [첨부파일이 보이는 제출 화면](images/amd-post-end.png) · [재현 자료를 파일별로 보기](evidence/README.txt) · [제출 파일의 SHA-256](submission/SHA256SUMS)

## 보드에서 호스트까지

시험 환경은 ALINX AX7015B 보드(XC7Z015), PCIe Gen2 ×2, XDMA 4.2 rev 2, AXI4 Memory Mapped, 64-bit 송신 경로와 125 MHz 클록입니다. Vivado 2025.2 빌드 6299465로 회로를 생성했습니다.

```mermaid
flowchart LR
  A["보드 DDR<br/>0x20000000"] -->|AXI 읽기| B["XDMA<br/>카드에서 호스트로"]
  B --> C["요청 변환 회로<br/>헤더와 데이터 배열"]
  C -->|"내부 TX 관측"| D["PCIe Endpoint"]
  D -->|"Memory Write"| E["Ubuntu 호스트<br/>수신 버퍼"]
```

XDMA는 PCIe로 메모리 사이에 데이터를 옮기는 AMD의 DMA 회로입니다. 호스트 프로그램이 카드에서 읽어 오는 방향을 C2H(Card to Host)라고 합니다. 같은 동작을 카드 입장에서 보면 호스트의 메모리에 데이터를 쓰는 요청입니다. 이 때문에 수신 데이터 불일치를 추적할 때도 송신 측의 Memory Write 패킷을 살펴봤습니다.

## 실패 조건을 좁힌 비교

| 실물 기록 | 회로 | 목적지 DMA 주소 | 요청량 | 호스트에서 확인한 값 |
| --- | --- | --- | ---: | --- |
| A4 | 원본 | `0x000000038EFDA000` | 4 B | `A5 A5 A5 A5` 유지, 치명적 오류 1건 증가 |
| A4_low | 원본 | `0x00000000297C6000` | 4 B | `20 24 FB EF` 일치 |
| A12 | 원본 | `0x00000003327E2000` | 12 B | 12 B 모두 일치 |
| B4 | 실험용 수정본 | `0x00000004587C0000` | 4 B | `20 24 FB EF` 일치 |

[실물 관측표](evidence/hardware_matrix.csv)에서 같은 원본 회로로 주소를 낮추거나 길이를 늘리면 데이터가 도착했습니다. A4_low는 주소를 32 bit로 제한한 별도 드라이버를 사용했습니다. 높은 주소와 4바이트 길이가 겹치는 A4에서 패킷이 끊기는 지점을 추적했습니다.

## 주소 다음에 데이터가 들어갈 자리

1 DW(Double Word)는 4바이트입니다. 실패한 요청의 헤더는 4 DW, 데이터는 1 DW이므로 총 20바이트가 필요합니다. 폭이 64 bit인 내부 경로는 한 번에 최대 8바이트를 보냅니다. 따라서 8 + 8 + 4바이트, 세 번의 전송이 필요합니다.

| FPGA 내부 관측 | 샘플 512 | 샘플 513 | 샘플 514 |
| --- | --- | --- | --- |
| 전송할 내용 | 요청 정보 8 B | 목적지 주소 8 B | 데이터 4 B |
| A4 원본 | 전송 | 주소 전송과 동시에 종료 | 유효한 전송 없음 |
| B4 수정본 | 전송 | 주소 전송 후 계속 | 데이터 전송과 동시에 종료 |

512~514는 FPGA 내부 로직 분석기(ILA)가 한 클록마다 붙인 표본 번호입니다. 각 캡처에서 512가 트리거 지점이고, 다음 칸까지 8 ns입니다. [실제 TX 신호](evidence/hardware_windows.csv)에서 `TVALID`와 `TREADY`가 함께 1인 표본만 세고, 그중 `TLAST`가 1인 곳에서 패킷이 끝난 것으로 판정했습니다.

## 실물 시험과 동일 입력 재생

A4와 B4는 호스트가 할당한 DMA 주소가 서로 달랐습니다. 그래서 후속 실물 시험에서 요청 입력과 수신 준비 신호를 기록하고, 그 입력을 새로 생성한 원본 회로에 재생했습니다. 4바이트 요청은 20바이트 중 16바이트에서 끝났고, 12바이트 대조군은 28바이트를 모두 전송했습니다. 두 시뮬레이터에서 같은 결과를 얻었습니다.

- [원인 추적과 변경 전후 비교](analysis.ko.md)에서 주소 해석, 두 조건을 따로 바꾼 시험, 원본 실물에서 관측하지 못한 항목을 설명합니다.
- [입력 재생 방법](evidence/STOCK_REPLAY.txt)과 [예상 출력](evidence/stock_results.txt)을 함께 보면 보드 없이도 같은 모듈을 시험할 수 있습니다.
- [경계 조건 26건](evidence/edge_matrix.csv)은 공개 사례의 조건으로 만든 합성 입력입니다. 실물 시험 횟수와 구분했습니다.

## English summary

[An AMD engineer reproduced the failure in simulation](https://adaptivesupport.amd.com/s/question/0D5Pd00002EMRtWKAX/7-series-xdma-42-c2h-early-tlast-on-a-1dw-mwr64-in-the-64bit-tx-path?language=en_US). For a write of one DWORD or less with a four-DWORD header on the 64-bit path, the second beat ended the packet before the payload. The engineer reported that accounting for `req_4dw` in both the next-state decision and the `TLAST` logic resolved the simulation failure. They filed a ticket with the XDMA IP developers for review. The reply did not confirm a released patch or a fixed IP version. [Screenshot of the AMD response](images/amd-rcousteau-answer.png).

On an AX7015B with a 64-bit XDMA 4.2 rev 2 transmit path, a four-byte card-to-host read returned 4 while the host buffer retained its fill pattern. The internal trace showed the write ending on the address beat. The four-DWORD header occupied both accepted beats, leaving no room for the payload.

I changed the end-of-packet and state-transition conditions in a local copy. The modified board delivered the expected bytes. Since the two board runs used different DMA addresses, I also replayed a later captured request against a freshly generated stock formatter. XSim and Icarus both showed an early end at 16 of 20 bytes. The 12-byte control produced all 28 bytes.

The [report](submission/02_XDMA_C2H_report.pdf) describes the measurements and their limits. The [reproducer](evidence/README.txt) includes testbenches, vectors and captured records. Generate the vendor module locally with Vivado. The traces are internal to the FPGA.

Yoon Il Pyung · [GitHub](https://github.com/yoonip) · [dlfvud777@naver.com](mailto:dlfvud777@naver.com) · [구현 프로젝트 목록](../README.md)
