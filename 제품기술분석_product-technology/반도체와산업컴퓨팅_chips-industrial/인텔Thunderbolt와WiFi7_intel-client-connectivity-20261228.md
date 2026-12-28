# Intel 기술 리뷰 IV-D — Thunderbolt 5·USB4·DisplayPort·Wi-Fi 7 R2

기준일 2026-12-28. Intel의 client connectivity 공개 사양과 시스템 검증 관점의 독립 리뷰. Thunderbolt 5는 2023-09-12 발표, 2024년부터 제품 등장 예정이었던 기술이며 2026년 신규 규격이라고 쓰지 않는다. Wi-Fi 7 R2 모듈은 Q4 2025 공개 SKU이다. 실제 PC/도크/무선 장비를 시험하지 않았다.

## 1. 같은 USB-C 모양, 서로 다른 기능

USB Type-C는 connector form factor. USB4는 데이터 통신 규격, Thunderbolt는 관련 표준을 활용하는 인증된 connectivity technology, DisplayPort는 display transport, USB Power Delivery는 power negotiation에 관한 표준이다. 지원되는 조합과 케이블 성능은 기기별로 다르다.

| 항목 | Thunderbolt 4 | Thunderbolt 5 |
|---|---:|---:|
| 기본 link rate (각 방향) | 40Gbps | 80Gbps |
| Bandwidth Boost | 해당 없음 | 120Gbps / reverse 40Gbps |
| Intel 공개 PCIe data requirement | 32Gbps | 64Gbps |
| USB Type-C | yes | yes |
| mandatory certification | yes | yes |
| DMA protection | Intel VT-d 기반 요구 | Intel VT-d 기반 요구 |

출처 [T1,T2]. 120Gbps는 asymmetric mode이며 120Gbps full duplex가 아니다. 64Gbps PCIe tunnel capability는 SSD의 파일 전송 속도가 아니다. 모든 USB-C 케이블이 80/120Gbps 또는 240W 충전을 지원하지 않는다. 현재 Intel overview와 2023 최초 발표의 케이블 길이 조건은 인증 및 제품 세대에 따라 해석해야 한다.

```mermaid
flowchart TD
  H[Host CPU and IO] --> R[Thunderbolt / USB4 router]
  G[GPU display output] --> R
  U[USB controller] --> R
  R --> C[USB-C cable / physical link]
  C --> D[Dock router]
  D --> P[PCIe endpoint / SSD]
  D --> M[DisplayPort monitor]
  D --> X[USB peripherals]
  S[Power Delivery negotiation] -.-> C
```

display/PCIe/USB traffic은 공유 transport의 allocation을 사용한다. Power Delivery는 전송률의 숫자와 별개다. 공식 port, cable, dock의 지원표를 조합해 판단한다.

## 2. PHY: PAM-3

Thunderbolt 5는 PAM-3 signaling을 도입했다고 Intel은 발표했다 [T2]. NRZ는 두 레벨, PAM-3는 세 레벨, PAM-4는 네 레벨을 이용한다. modulation level이 늘면 symbol당 정보량을 높일 기회가 있으나 receiver noise margin, equalization, coding, channel loss 및 jitter가 중요해진다.

MODEL: ideal alphabet information log2(M). M=2 →1 bit/symbol, M=3→1.585, M=4→2. 실제 PAM-3의 coding scheme 및 protocol overhead는 이 이론 상한과 다르다. 실제 baud rate를 단순히 80Gbps/log2(3)으로 계산하여 전체 multi-lane 링크에 적용하지 않는다. 실제 symbol mapping, lane count, link architecture 및 coding이 필요하다.

검증 도구 역할: scope와 compliance fixtures는 electrical signal quality, protocol analyzer는 link/transaction, OS log는 enumeration 및 driver state를 확인. software file copy가 정상이어도 electrical compliance를 증명하지 않는다.

## 3. 4K/8K display bandwidth arithmetic

Uncompressed active image payload=width×height×fps×bits/pixel. RGB 8bpc는 24bpp, RGB 10bpc는 30bpp. blanking, transport encoding, overhead, compression, chroma subsampling은 별도.

| MODEL | active image payload |
|---|---:|
| 3840×2160 60Hz 24bpp | 11.943936Gbps |
| 3840×2160 144Hz 30bpp | 35.831808Gbps |
| 7680×4320 60Hz 30bpp | 59.71968Gbps |
| 두 개 8K60 30bpp | 119.43936Gbps |

두 8K60 30bpp의 active pixels만 119.44Gbps이므로 120Gbps link에 그대로 들어간다고 단정할 수 없다. 실제 DisplayPort transport, DSC, timings, refresh, bit depth 및 device support가 필요하다. Intel의 dual 8K support 광고 [T1]는 지원 조건에 따라 해석한다.

### 3.1 Storage throughput

PCIe tunnel capability 64Gbps → 단순 환산 8GB/s raw upper bound. 32Gbps → 4GB/s. 실제 SSD controller, NVMe command processing, queue depth, host memory, filesystem, cable, thermal throttling, tunnel overhead가 개입한다. 100GB file을 5GB/s effective speed로 전송하면 이상 20s. file 수, metadata, cache 및 source/destination media 때문에 시간이 달라진다.

### 3.2 충전 및 cable

Power P=VI. 240W는 예시로 48V×5A의 nominal product arithmetic과 대응할 수 있으나, 실제 charging은 supported negotiated USB PD profiles, EPR cable, source/sink capability 및 OEM policy에 따른다. 모든 Thunderbolt 5 host가 240W를 받아들인다는 뜻이 아니다. 임의 전압 또는 current를 인가하지 않는다. 인증 charger, cable, dock의 정격과 보호 기능을 사용한다.

## 4. Thunderbolt Share

2026-07-13에 검토된 Intel product brief [T3]는 Thunderbolt 4/5 networking 기반 PC 간 파일 및 화면/입력 공유 기능과 TB4 최대 20Gbps, TB5 최대 40Gbps PC-to-PC network capability를 설명한다. 최소 하나의 licensed PC 또는 accessory가 필요하다 [T4]. 2026년 12월 확인된 download page [T5]는 OS 및 설치 조건도 설명한다.

40Gbps network는 단순히 80Gbps port speed와 동일하지 않다. file transfer throughput은 OS/network stack, application protocol, source/destination storage, queue, CPU에 의존한다. Thunderbolt Share의 software licensing 및 supported OS 조건을 특정 제품에서 확인해야 한다.

## 5. Thunderbolt qualification matrix

| ID | 검증 | evidence |
|---|---|---|
| T01 | cable and port combinations | certified identities and negotiated modes |
| T02 | dock enumeration | expected device inventory |
| T03 | storage-only workload | checksum and sustained throughput |
| T04 | display-only | supported resolution/refresh/color |
| T05 | display + storage | correct outputs and shared BW |
| T06 | supported Bandwidth Boost | negotiated mode and workload behavior |
| T07 | power source/sink | approved profiles and telemetry |
| T08 | repeated connect/disconnect | data integrity and lifecycle |
| T09 | sleep/resume | restored devices and display |
| T10 | daisy-chain supported devices | topology and end-to-end data |
| T11 | backward compatibility | supported TB/USB configurations |
| T12 | approved OS and drivers | versioned compatibility results |
| T13 | authorized DMA protection policy | normal approved device behavior |
| T14 | PC-to-PC Share | license, correct file and screen outputs |
| T15 | long load | thermal and reliability within rating |

실제 장비에 실행하지 않은 제안이다. DMA 보호를 비활성화하거나 다른 장치에 접근하는 방법을 포함하지 않는다.

## 6. Wi-Fi 7: OFDM, QAM, channel width, MLO

Intel Wi-Fi 7 family [W1,W2]는 최대 320MHz channel, 4096-QAM, Multi-Link Operation, Multi-RU puncturing을 활용한다. IEEE 802.11be 계열 기능은 access point, client, regulatory domain, OS/driver/firmware에 의존한다.

| Intel SKU | 공개 peak rate | configuration | 출시 분기 |
|---|---:|---|---|
| BE200 | 5.8Gbps | 2×2, 320MHz, 4096QAM | Q3 2023 |
| BE201 | 5.8Gbps | 2×2, 320MHz, 4096QAM | Q2 2024 |
| BE202 | 2.4Gbps | 2×2, 160MHz, 1024QAM | Q3 2023 |
| BE211 (R2) | 5.8Gbps | 2×2, 320MHz, 4096QAM | Q4 2025 |
| BE213 (R2) | 2.8Gbps | 2×2, 160MHz, 4096QAM | Q4 2025 |

공개 family 표를 요약했다. 320MHz channel은 6GHz 등 규제상 사용 가능한 대역 및 AP 지원에 따라 달라진다. 한국 등 각 국가의 정확한 사용 허용 채널은 최신 규정을 확인해야 한다. 이 글에서는 특정 국가의 허용 채널이나 출력 조건을 확정하지 않는다.

### 6.1 4096-QAM의 의미

log2(4096)=12 bits per ideal symbol, log2(1024)=10. 동일 symbol rate/coding/spatial streams 가정에서 modulation-only ratio=1.2. 160→320MHz channel ratio=2. 합산 이상 ratio 2.4. 그러나 높은-order QAM은 더 높은 signal quality를 요구하고 실제 link adaptation은 MCS, SNR, interference, error rate에 따라 바뀐다.

OFDM은 frequency subcarriers를 이용한다. Wi-Fi throughput은 useful subcarriers, coding rate, GI, channel width, spatial streams, protocol overhead 등에 의존한다. 320MHz×12×2=7.68Gbps를 실제 PHY rate로 사용하면 안 된다. 5.8Gbps는 특정 최대 PHY 조건의 공개 사양이다.

### 6.2 Multi-Link Operation

```mermaid
flowchart LR
  A[Application traffic] --> Q[MAC scheduling]
  Q --> B[Link A: supported band]
  Q --> C[Link B: supported band]
  B --> P[Multi-link AP]
  C --> P
  P --> N[LAN or internet]
```

MLO는 여러 link를 함께 사용해 throughput/latency/reliability를 개선할 기회를 준다. simultaneous transmission, scheduling 및 link mode가 제품에 따라 다르다. 인터넷 가입 회선, AP wired backhaul, server가 bottleneck이면 무선 link peak가 파일 전송률로 이어지지 않는다.

MODEL: 5.8Gbps PHY × assumed efficiency 0.6 =3.48Gbps goodput; wired backhaul 2.5Gbps이면 전체 theoretical upper bound min(3.48,2.5)=2.5Gbps. 이 효율은 실제 BE211 측정값이 아니다. Wi-Fi 공유 매체와 retransmission, contention 및 TCP/UDP semantics에 따라 크게 달라진다.

### 6.3 Puncturing과 interference

Wide channel의 일부가 사용하기 곤란한 경우 supported puncturing mode가 사용 가능한 부분을 활용하도록 도울 수 있다. 가능한 pattern은 규격/제품에 제한된다. 320MHz 중 80MHz를 제외하면 단순 geometric fraction 75%이지만 실효 throughput가 정확히 75%라고 단정하지 않는다.

### 6.4 RF 검증

| layer | 측정 |
|---|---|
| PHY | EVM, signal level, MCS, channel width |
| MAC | retransmission, airtime, link scheduling |
| transport | TCP/UDP goodput, packet loss |
| app | latency, jitter, video/game quality |
| mobility | supported roam, reconnect time |
| power | sleep, idle, battery energy |
| coexistence | Bluetooth and Wi-Fi supported configurations |
| compliance | certified domain, permitted channels and power |

정상적인 자가 소유 AP 및 격리된 LAN에서 동일 distance/obstacle/channel/environment를 비교한다. 공격적인 무선 traffic, jamming, 다른 사람 네트워크에 대한 시험은 포함하지 않는다.

## 7. 결론

유선과 무선 interface 검증에서 가장 중요한 것은 PHY rate, protocol payload, application goodput, latency 및 error telemetry를 구분하는 것이다. Thunderbolt 5와 Wi-Fi 7 R2는 큰 headline 숫자를 제공하지만 실제 성능은 전체 경로의 가장 느린 계층과 호환성에 의해 제한된다.

## 출처 (2026-12-28 확인)

- [T1 Intel Thunderbolt overview](https://www.intel.com/content/www/us/en/architecture-and-technology/thunderbolt/overview.html)
- [T2 Thunderbolt 5 launch, 2023-09-12](https://www.intel.com/content/www/us/en/newsroom/news/intel-introduces-thunderbolt-5-standard.html)
- [T3 Share product brief, 2026-07-13 review](https://www.intel.com/content/www/us/en/support/articles/000101491/software.html)
- [T4 Share licensed configurations](https://www.intel.com/content/www/us/en/support/articles/000099003/software.html)
- [T5 Share download and requirements](https://www.intel.com/content/www/us/en/download/822291/thunderbolt-share.html)
- [W1 Intel Wi-Fi 7 overview](https://www.intel.com/content/www/us/en/products/details/wireless/wi-fi-7-series.html)
- [W2 Intel Korean product list](https://www.intel.co.kr/content/www/kr/ko/products/details/wireless/wi-fi-7-series/products.html)

수치는 공개 사양 또는 명시적인 arithmetic 예시다. 실제 interoperability/compliance 시험 및 독립 무선 benchmark는 확보하지 않았다.
