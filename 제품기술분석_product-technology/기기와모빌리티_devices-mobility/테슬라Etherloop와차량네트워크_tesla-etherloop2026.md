# Tesla Etherloop와 Automotive Ethernet — 차량 E/E 아키텍처의 진화

**2026-12-28 KST · 독립적인 공개자료 기반 엔지니어링 설계 검토.** Tesla 내부 자료, 실제 장비 측정 또는 제품 적합 판정이 아니다. 공식 공개 사실, 회사 주장, 연구 문헌, 설명용 가정을 구별한다. [공통 실험 소스](../tesla-extended-technology-lab.js) · [실행 결과](../tesla-extended-technology-lab-results.json) (72개 교육용 assertion). 제품 시험은 NOT RUN. 실제 차량/외부 시스템 접속·패킷 송신·설정 변경을 수행하지 않았다.

## 1. 공개 사실과 검토 방향
Tesla의 2024 Q4 실적자료(2025-01-29 SEC exhibit, slide 15)는 Cybertruck의 Gigabit Ethernet 기반 Etherloop와 분산 controller architecture를 소개했다. 제조사는 차체를 가로지르는 배선의 약 70%를 줄였다고 설명한다. 2023년 Pete Bannon의 엔지니어 인터뷰를 인용한 전문 매체는 양방향 loop 및 계획된 시간 분할을 언급했다. 이 수치는 차량 전체 배선 질량의 70% 감소가 아니며, 실제 packet schedule이나 모든 안전 관련 ECU가 동일 네트워크에 직접 연결된다는 뜻이 아니다. 정확한 PHY·프레임 형식·경로·신호 사양은 여기서 확인하지 않았다.

## 2. 분산 E/E에서 zonal architecture로
전통적인 기능별 ECU 구조는 기능 단위로 controller와 배선이 증가할 수 있다. Zonal architecture는 물리적으로 가까운 센서와 actuator의 I/O를 지역 controller에 모으고 상위 compute와 고대역폭 통신으로 연결하는 설계 방향이다. Domain architecture는 기능 단위, zonal은 위치 단위라는 분류이며 실제 제품에는 혼합 구조가 존재한다.

~~~mermaid
flowchart TD
  C[Central compute / application services] <--> F[Scheduled automotive fabric - conceptual]
  F <--> Z1[Zone A controller]
  F <--> Z2[Zone B controller]
  F <--> Z3[Zone C controller]
  Z1 <--> L1[Local sensors and loads]
  Z2 <--> L2[Local sensors and loads]
  Z3 <--> L3[Local sensors and loads]
  S[Independent safety and power requirements] -.-> C
  S -.-> Z1
  S -.-> Z2
~~~

이 관계도는 실제 Tesla 차량의 네트워크 맵·ECU 주소·링크 구조가 아니다. 배선 감소는 기계적 packaging, connector 비용, 정비, EMI 및 전압 분배와 함께 평가한다. 48V 전장은 power delivery이고 Etherloop는 data delivery로 서로 다른 기능이다.

## 3. CAN, LIN, Ethernet을 비교하는 올바른 방법
| 기술 | 일반적인 사용 특성 | 평가할 제약 |
| --- | --- | --- |
| LIN | 단순 저속 주변장치 | schedule과 저비용 |
| Classical CAN | 짧은 제어 메시지, 우선순위 arbitration | bus utilization, latency and frame overhead |
| CAN FD | 늘어난 payload와 data-phase rate | transceiver, arbitration/data timing |
| Automotive Ethernet | 고대역폭 데이터, 여러 flow | PHY, switching, timing and resource isolation |
| TSN | Ethernet의 결정적 서비스 지원 기술군 | time synchronization, traffic scheduling, bounded latency |

TSN(IEEE 802.1)의 일반 개념과 Tesla Etherloop의 실제 구현을 동일시하지 않는다. Gigabit이 기존 통신보다 1,000배 빠르다는 회사 표현은 비교 대상의 물리 비트율에 따른 산술이며 실제 application latency 개선율이 아니다.

## 4. Serialization, useful throughput, latency
frame payload L bytes, overhead H bytes, line rate R bit/s일 때 serialization = 8(L+H)/R; useful payload fraction = L/(L+H). 교육용 H=38 bytes로 Ethernet header/FCS/preamble/IFG에 해당하는 단순 model을 사용했다. VLAN, PHY encoding, minimum payload padding, application headers, switches, propagation 및 queue는 별도이다. 9000B는 generic jumbo-frame 가정이지 차량이 지원한다는 의미가 아니다.

| Line rate Mbps | Payload B | Serialization µs | Payload fraction | Payload rate Mbps |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 64 | 8.160 | 62.75% | 62.75 |
| 100 | 256 | 23.520 | 87.07% | 87.07 |
| 100 | 1500 | 123.040 | 97.53% | 97.53 |
| 100 | 9000 | 723.040 | 99.58% | 99.58 |
| 1000 | 64 | 0.816 | 62.75% | 627.45 |
| 1000 | 256 | 2.352 | 87.07% | 870.75 |
| 1000 | 1500 | 12.304 | 97.53% | 975.29 |
| 1000 | 9000 | 72.304 | 99.58% | 995.80 |
| 100000 | 64 | 0.008 | 62.75% | 62745.10 |
| 100000 | 256 | 0.024 | 87.07% | 87074.83 |
| 100000 | 1500 | 0.123 | 97.53% | 97529.26 |
| 100000 | 9000 | 0.723 | 99.58% | 99579.55 |

~~~mermaid
xychart-beta
  title "Illustrative serialization at 1 Gb/s (microseconds)"
  x-axis ["64B","256B","1500B","9000B"]
  y-axis "us" 0 --> 75
  bar [0.816,2.352,12.304,72.304]
~~~

전송 지연은 serialization + propagation + processing + queuing + scheduling wait의 합이다. 높은 line rate는 serialization을 줄이지만 application deadline을 보장하지 않는다. 평균 throughput, worst-case frame age, deadline misses, packet loss, jitter를 각각 측정한다.

## 5. 결정적 서비스와 혼합 트래픽
일반적으로 여러 종류의 traffic을 하나의 fabric에 통합하면 큰 영상·진단 데이터가 짧은 제어 관련 데이터의 지연을 악화시킬 수 있다. 정해진 resource budget, scheduling, congestion management, time synchronization, buffer bounds를 함께 설계해야 한다.

| 요구사항 | 측정해야 할 것 |
| --- | --- |
| Timing | release-to-delivery p50/p99/max; clock uncertainty |
| Bandwidth | offered load, delivered payload, overrun/drop counts |
| Isolation | 동일 reference workload에서 다른 traffic 유무에 따른 tail 차이 |
| Continuity | 승인된 장애 조건 후 서비스 상태와 회복 시간 |
| Integrity | 독립 golden data, length/sequence, error reporting |
| Energy | link+controller power at representative workloads |

양방향 경로가 존재하더라도 공통 clock, power, connector, software, physical location 등 common-cause dependency를 별도로 평가한다. 단순한 두 경로 존재만으로 fail-operational이라고 주장할 수 없다.

## 6. PHY 및 SI/PI 검증 관점
Automotive Ethernet은 환경 변화, EMI/EMC, harness routing, connector, PHY interoperability, cable return loss와 insertion loss 등의 영향을 받는다. IEEE 802.3 및 OPEN Alliance 공개 요구는 일반적인 기준점이다. 실제 Tesla PHY part number나 signal settings를 추정하지 않는다.

- Link bring-up: 승인된 개발 보드의 rate, training status, link-state history.
- Integrity: 신뢰할 수 있는 기준 데이터와 수신 결과 비교; CRC error는 raw BER와 다른 지표.
- Margin: approved voltage/temperature and channel conditions에서 link performance를 특성화.
- System stress: DMA, CPU, memory, concurrent traffic의 영향을 같은 trace에서 비교.
- Reset: epoch, configuration version, stale state 및 recovery evidence.
- EMC: 규정이 적용되는 시험 시설에서 정해진 조건으로 검증.

## 7. DVP&R 제안
| ID | 항목 | 필요한 독립 근거 | 실제 제품 |
| --- | --- | --- | --- |
| ETH-01 | Architecture contract | versioned requirements and integration boundary | NOT RUN |
| ETH-02 | PHY/interoperability | approved lab qualification, channel conditions | NOT RUN |
| ETH-03 | Timing | synchronized reference events and tails | NOT RUN |
| ETH-04 | Bandwidth | delivered payload and load definitions | NOT RUN |
| ETH-05 | Concurrent workloads | paired performance and resource counters | NOT RUN |
| ETH-06 | Data integrity | golden records, counters, coverage | NOT RUN |
| ETH-07 | Recovery | approved simulated reset and state evidence | NOT RUN |
| ETH-08 | Power and thermal | rail, thermal and performance correlations | NOT RUN |
| ETH-09 | EMC/EMI | applicable qualified compliance report | NOT RUN |
| ETH-10 | System safety | independent hazard and acceptance evidence | NOT RUN |

## 8. 리더의 질문과 참조 자료
가장 중요한 질문은 차량 배선을 줄였는지뿐 아니라 공유 자원에 대한 시간·공간적 격리와 환경 내구성 증거를 확보했는지다. Post-Silicon 관점에서는 driver의 DMA descriptor, CPU cache visibility, link counters, timebase 및 end-to-end trace를 함께 봐야 한다. 여기서는 차량 네트워크에 연결하거나 내부 topology를 재구성하는 작업을 하지 않았다.

- [Tesla Q4 2024 update, SEC exhibit, slide 15](https://www.sec.gov/Archives/edgar/data/1318605/000162828025002993/exhibit991.htm), 회사 공개 Etherloop·배선 설명.
- [The Autopian: Cybertruck engineers and designers interview](https://www.theautopian.com/heres-what-manufacturing-expert-sandy-munro-learned-when-he-spoke-with-the-tesla-cybertrucks-engineers-and-designers/), 2023년 공개 발언의 전문 매체 전재.
- [IEEE 802.1 TSN](https://1.ieee802.org/tsn/), 일반적인 시간 결정적 Ethernet 기술.
- [OPEN Alliance](https://opensig.org/), 일반 자동차 Ethernet 생태계.
