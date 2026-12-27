# 01. PCIe 설정 공간과 TLP — 연결 상태부터 패킷까지

[목차](README.md) · [소스](diagnostics.py)

## 1. 네 가지 관측 층

~~~mermaid
flowchart TD
    A["Application / driver"] --> B["Transaction: MRd, MWr, completion"]
    B --> C["Data link: sequence / replay / credits"]
    C --> D["Physical: link training / lanes / symbols"]
    E["Config space / capabilities"] -.-> B
    E -.-> D
~~~

Configuration space는 장치 식별과 기능/상태 register 정보다. TLP(Transaction Layer Packet)는 읽기/쓰기/완료 등의 거래 정보다. Data Link Layer 및 Physical Layer의 replay, link state, eye, jitter는 별도 계측과 해석이 필요하다. host driver DMA success는 이들 모든 층의 compliance를 증명하지 않는다.

lspci의 Gen2 x2 capability와 negotiated Gen1 x1은 실제 연결 조건이 최대 지원값과 다르다는 뜻이다. root port capability, 플랫폼 설정, reset/refclk, lane routing, channel, link training 등의 후보를 조사한다. 단일 상태만으로 PHY나 RTL bug를 확정하지 않는다.

## 2. Config space 확인

관리 중인 전용 Linux host의 승인된 시험 장치에서:

~~~bash
lspci -nn
lspci -t
lspci -nnk
# 실제 BDF로 치환한다. 아래는 예시이다.
BDF=0000:01:00.0
lspci -s "$BDF" -vv
cat "/sys/bus/pci/devices/$BDF/resource"
readlink "/sys/bus/pci/devices/$BDF/driver"
~~~

BDF는 Domain:Bus:Device.Function이다. vendor/device ID와 driver bind, resource와 topology를 서로 연결한다. lspci -vv는 접근 가능 범위에 따라 정보를 표시한다. 모든 extended config를 임의로 dump하지 않는다. 일부 장치의 config 접근은 부작용이나 시스템 문제를 일으킬 수 있으므로 제조사 문서와 승인된 캡처 방법을 사용한다. 이 실습에서 live config read를 자동 수행하지 않는다.

| conventional config offset | 폭 | 설명 |
| --- | --- | --- |
| 0x00 | 16 bit | Vendor ID |
| 0x02 | 16 bit | Device ID |
| 0x06 | 16 bit | Status; bit 4는 capability list indication |
| 0x09~0x0b | 24 bit | programming interface / subclass / base class |
| 0x0e | 8 bit | Header Type; bit 7은 multifunction indication |
| 0x34 | 8 bit | 지원 Type 0/1 header의 capability pointer |
| capability + 0 | 8 bit | Capability ID |
| capability + 1 | 8 bit | Next pointer |

config dump의 multi-byte register는 little endian 형식으로 해석한다. 처음 4바이트가 EE 10 22 70이라면 vendor=0x10EE, device=0x7022다. 이 값은 예제 generator에서 사용하는 합성 데이터이며 실제 시스템에서 읽은 것이 아니다.

PCIe capability ID는 0x10이다. 해당 capability의 version/type을 확인한 뒤 지원하는 link register를 해석한다. RC Integrated Endpoint나 Event Collector는 link register가 있는 장치라고 가정하지 않는다.

| PCIe capability 상대 offset | 필드 |
| --- | --- |
| +0x02 | PCI Express Capabilities; version/type |
| +0x0c | Link Capabilities; speed code/maximum link width |
| +0x12 | Link Status; current speed/negotiated width 등 |

현재 구현의 GT/s 표는 code 1~6을 변환한다. 알려지지 않은 코드는 current_gtps=null로 남긴다. Link Capabilities의 속도 코드는 그대로 보고하며 모든 지원 속도 벡터를 해석하지 않는다. DLL Link Active bit는 해당 reporting capability가 있을 때만 의미를 부여한다. speed/width의 제품 합격 기준은 별도 test plan에 있다.

## 3. 합성 config 분석

~~~bash
python3 make_examples.py demo-001
python3 diagnostics.py pci demo-001/pci.bin
~~~

생성 파일은 256-byte synthetic capture다. 코드의 핵심:

~~~python
cap = int.from_bytes(data[p+0x0c:p+0x10], 'little')
status = int.from_bytes(data[p+0x12:p+0x14], 'little')
maximum_width = (cap >> 4) & 63
negotiated_width = (status >> 4) & 63
~~~

실제 구현은 범위, pointer alignment, cyclic list, truncation을 확인한다. 지원 범위는 conventional header Type 0/1과 conventional capability list다. Extended Capabilities(0x100 이후), BAR sizing, MSI-X table, AER register 전부, vendor-specific fields, device security, register side effect를 완전히 해석하지 않는다.

실행 결과: synthetic maximum width x2, capability speed code 2, current width x1, current 2.5 GT/s. 실제 AX7015B failure를 검출한 결과가 아니다.

## 4. 제한된 TLP의 DWORD 구조

DWORD(DW)는 32bit/4byte다. 아래 그림은 일반 non-FLIT Memory Request 중 제한된 3DW/4DW 헤더를 위한 개념도다.

~~~text
DW0 : Fmt / Type / attributes and flags / Length[9:0]
DW1 : Requester ID[15:0] / 8-bit Tag / Last BE / First BE
DW2 : 32-bit address[31:2] + low bits   (3DW)
      or address[63:32]                 (4DW)
DW3 : address[31:2] + low bits          (4DW only)
following DWs: payload for MWr (no payload for MRd)
~~~

| Fmt | Type | 제한된 decoder의 의미 |
| --- | --- | --- |
| 000 | 00000 | 3DW MRd |
| 001 | 00000 | 4DW MRd |
| 010 | 00000 | 3DW MWr |
| 011 | 00000 | 4DW MWr |

MRd의 length가 요청하는 DW span을 뜻하며 해당 request에 read payload가 있는 것은 아니다. 실제 데이터는 completion에서 돌아온다. MWr은 data payload를 포함한다. Length field 0은 해당 memory request에서 1024DW encoding이다. First/Last Byte Enable은 첫/마지막 DW에서 활성 byte를 나타낸다. DW span=length×4를 실제 enabled bytes나 DMA application bytes로 간주하면 안 된다. hint/extended tag/digest/format을 사용하면 헤더 해석 방식도 달라진다.

## 5. 64-bit MWr의 수동 계산

~~~json
["0x60000002", "0x123408ff", "0x1", "0x2000",
 "0x11111111", "0x22222222"]
~~~

이 입력은 canonical DWORD 정수 배열이다. 실제 analyzer export의 wire/byte lane/endianness와 다를 수 있으므로 export format에 맞게 변환한다. 7-series AXI4-Stream의 TDATA byte ordering도 AMD IP 매뉴얼을 확인한다. raw bitstream, pcap 또는 모든 protocol analyzer 파일 형식을 직접 읽는 코드는 아니다.

- DW0의 Fmt=3, Type=0, Length=2 → 4DW write request, 2DW data.
- DW1의 Requester ID=0x1234, tag8=8, First BE=15, Last BE=15.
- DW2/DW3 조합 주소=0x0000000100002000.
- payload span=8byte; 실제 payload DW 수=2.

~~~bash
python3 diagnostics.py tlp demo-001/tlp.json
~~~

실제 분석 결과: MWr, header_dw=4, length_dw=2, address=0x100002000, payload_dw=2.

## 6. 4 KiB 경계 검사

가상 예에서 0xffc 주소에 길이 1DW이면 마지막 4byte까지 페이지 경계 안에 있다. 길이 2DW의 요청 span이면 다음 4KiB 영역을 침범한다. 제한 decoder는 다음 조건을 검사한다.

~~~python
if (address & 4095) + length * 4 > 4096:
    raise ValueError("request DW span crosses 4 KiB boundary")
~~~

PCIe Memory Request의 4KiB boundary 규칙과 application DMA length는 다른 층이다. DMA가 4097byte를 요청했다고 하나의 TLP가 4097byte를 전송하는 것은 아니다. DMA engine이 TLP를 분할할 수 있고 MPS/MRRS, BE, alignment 등도 관련된다.

decoder는 TH/TD 및 extended tag가 있는 packet, prefix, FLIT, TPH, non-memory type, payload length 불일치 등을 처리 대상에서 제외한다. BE의 모든 연속성 예외, attributes, completions, ECRC/LCRC, flow control, replay, ordering, link encoding, MPS/MRRS, malformed packet의 모든 조건은 검사하지 않는다. decode 성공은 compliance PASS가 아니다. 실제 analyzer 및 적용 규격/검증 절차가 필요하다.

## 7. 실물 실패 분석 순서

| 관측 | 다음 도구 | 근거 |
| --- | --- | --- |
| 장치 미열거 | scope, JTAG/FPGA logs, root port status | rail/refclk/reset/link training |
| ID 정상, driver 없음 | lspci -nnk, modinfo, dmesg | driver match/probe |
| link width/rate 감소 | lspci -vv, 양 endpoint, analyzer/BERT | capability, training, channel |
| DMA timeout | driver trace, IRQ, ILA, protocol analyzer | submit, completion, ownership |
| 일부 byte mismatch | C comparator, raw capture, ILA | offset, alignment, BE, cache |
| AER 증가 | 지원 AER logs/counters, analyzer | error type, delta, reset epoch |

first failure timestamp와 정상 configuration을 보존한다. config register, PHY setting, LTSSM control을 임의로 쓰거나 링크를 강제로 retrain하지 않는다.

참고: [Linux PCI register 정의](https://github.com/torvalds/linux/blob/master/include/uapi/linux/pci_regs.h), [Linux PCI sysfs](https://docs.kernel.org/PCI/sysfs-pci.html), [PCI-SIG](https://pcisig.com/), [AMD 7 Series PCIe IP 문서](https://docs.amd.com/r/en-US/pg054-7series-pcie). 공개 register 정의와 벤더 문서를 기준으로 제한된 분석을 구현했다. 실제 장치와 정식 compliance는 미검증이다.
