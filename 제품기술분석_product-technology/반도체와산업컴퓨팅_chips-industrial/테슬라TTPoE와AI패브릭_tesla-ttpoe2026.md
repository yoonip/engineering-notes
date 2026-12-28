# Tesla TTPoE — Dojo의 전송 프로토콜과 AI 데이터센터 interconnect

**2026-12-28 KST · 독립적인 공개자료 기반 엔지니어링 설계 검토.** Tesla 내부 자료, 실제 장비 측정 또는 제품 적합 판정이 아니다. 공식 공개 사실, 회사 주장, 연구 문헌, 설명용 가정을 구별한다. [공통 실험 소스](../tesla-extended-technology-lab.js) · [실행 결과](../tesla-extended-technology-lab-results.json) (72개 교육용 assertion). 제품 시험은 NOT RUN. 실제 차량/외부 시스템 접속·패킷 송신·설정 변경을 수행하지 않았다.

## 1. 공개 소스가 의미하는 것
Tesla의 공식 [teslamotors/ttpoe](https://github.com/teslamotors/ttpoe) README(2024-09-13)는 Hot Chips 2024에서 공개된 Tesla Transport Protocol over Ethernet, UEC 참여, Dojo v1의 hardware transport 적용을 설명한다. 회사는 대규모 동시 endpoint 및 hardware에서 처리하는 전송을 소개했다. 공개 Linux 모듈·시험 자료의 존재는 실제 Dojo 모든 hardware RTL, ASIC 설계, 현재 Dojo3 deployment, 실측 latency가 공개됐다는 의미가 아니다.

Etherloop는 차량의 E/E 통신이고 TTPoE는 AI compute fabric의 전송 기술이다. 이름에 Ethernet이 공통이지만 같은 프로토콜이나 동일한 use case로 간주하지 않는다.

## 2. 왜 AI accelerator에 전송이 중요한가
분산 학습에서 worker는 activation, gradient, parameter, collective data를 주고받는다. 실제 training step은 kernel compute, communication, synchronization, memory, storage 및 restart overhead에 영향을 받는다.

~~~mermaid
flowchart LR
  A[Accelerator A] --> MA[Local memory]
  MA --> EA[Transport endpoint A]
  EA <--> F[Ethernet fabric]
  F <--> EB[Transport endpoint B]
  EB --> MB[Local memory]
  MB --> B[Accelerator B]
  H[Host/runtime supervision] -.-> EA
  H -.-> EB
~~~

일반적인 hardware-offload concept이다. 실제 Tesla packet header·retry state machine·주소·설정은 분석하지 않는다.

## 3. 전송 방식의 공통 개념
| 접근법 | 핵심 개념 | trade-off |
| --- | --- | --- |
| TCP/IP | reliable byte-stream transport | host/software path, congestion behavior |
| RDMA | 직접 memory movement를 지원하는 전송 접근 | memory registration and resource management |
| RoCE | Ethernet에서 RDMA 계열 서비스 | fabric configuration and congestion management |
| TTPoE | 공개 설명상 hardware-friendly reliable Ethernet transport | 실제 performance/compatibility는 independent qualification 필요 |
| UEC | AI/HPC 중심 공개 Ethernet 생태계 노력 | 버전과 구현별 적합성 별도 |

TCP/RDMA/RoCE의 실제 성능은 NIC offload, driver, OS, switch, topology 및 workload에 달라진다. TTPoE가 다른 모든 프로토콜보다 우수하다고 단정하지 않는다. Tesla 공개 README의 손실·재전송 처리 관련 설명을 일반 reliability/congestion 관리 문제로만 해석한다.

## 4. Bandwidth-delay product(BDP)
BDP=R×RTT/8 (R bit/s, RTT seconds, bytes). 실제 window·buffer sizing은 protocol semantics, workload burst, loss recovery, hardware limits 등에 따라 달라진다.

| Rate Gbps | 가상 RTT µs | BDP bytes |
| ---: | ---: | ---: |
| 1 | 100 | 12,500 |
| 100 | 100 | 1,250,000 |
| 400 | 20 | 1,000,000 |

100Gbps, RTT 100µs라면 약 1.25MB의 in-flight data scale이다. 이 값은 TTPoE의 실제 window나 queue 사양이 아니다. RTT가 증가하면 주어진 대역폭을 사용하기 위한 outstanding data도 증가할 수 있다.

## 5. Latency의 계층
serialization delay, propagation delay, endpoint processing, switching, queuing, acknowledgment/recovery, host-to-device handoff를 구별한다. [Etherloop 보고서](../기기와모빌리티_devices-mobility/테슬라Etherloop와차량네트워크_tesla-etherloop2026.md)의 generic serialization 표는 비교 학습용이다. 높은 처리량이 낮은 tail latency를 의미하지 않으며, 평균 fabric throughput과 collective completion time도 별개의 지표이다.

## 6. Workload에서 protocol 요구까지
가령 N=8 worker, 4GB gradient를 all-reduce할 경우 ring collective의 worker당 순수 payload는 2(N-1)S/N=7GB이다. effective throughput 100GB/s의 이상적인 bandwidth-only 항은 70ms. 실제 topology, collective algorithm, overlap, synchronization, errors, congestion, compute 스케줄은 추가된다. [Cortex/Dojo 기존 연구](테슬라CortexDojo반도체공장_tesla-compute-infrastructure2026.md)와 연결한다.

| workload | 평가할 항목 |
| --- | --- |
| Many short transfers | message rate, endpoint latency and overhead |
| Large bulk tensor | useful bandwidth and energy/byte |
| Collective | end-to-end completion, worker imbalance |
| Mixed flows | fairness, resource bounds and tails |
| Restart | consistency and checkpoint continuity |
| Long-duration | errors, thermal and recovery statistics |

## 7. Hardware offload와 silicon verification
하드웨어 transport engine을 사용하면 CPU 관여가 줄어들 가능성이 있으나, 하드웨어의 상태·버퍼·메모리 ownership·interrupt and error visibility가 검증되어야 한다. 소프트웨어 reference의 기능 검증, RTL simulation/emulation, FPGA 또는 승인된 silicon microbench, system-scale validation은 서로 다른 단계다.

| 구성 | 일반 검증 방법 |
| --- | --- |
| Endpoint | known reference input/output, state coverage |
| Memory path | descriptor completion and ownership evidence |
| Clock/reset | reset epoch, recovery consistency |
| PHY/SerDes | authorized margin and integrity characterization |
| Fabric | offered/delivered load and tail latency |
| Accelerator runtime | synchronized data and compute traces |
| Reliability | long-duration qualification and independent review |

공개 저장소를 실제로 빌드하거나 네트워크에 실행하지 않았다. 저장소의 공개 README와 최상위 디렉터리 목록에서 문서·커널 모듈·시험 구성의 존재를 확인했으며, 구현 전체를 code audit했다고 주장하지 않는다.

## 8. DVP&R
| ID | 항목 | 근거 | Product |
| --- | --- | --- | --- |
| FAB-01 | Endpoint functional contract | independently reviewed reference outputs | NOT RUN |
| FAB-02 | Numerical collective correctness | expected aggregate and tolerance | NOT RUN |
| FAB-03 | Memory handoff | approved golden buffers and trace | NOT RUN |
| FAB-04 | Effective throughput | measured payload rates at defined load | NOT RUN |
| FAB-05 | Tail latency | calibrated synchronized observations | NOT RUN |
| FAB-06 | Mixed workload fairness | bounded flow and resource accounting | NOT RUN |
| FAB-07 | Link qualification | approved SI/PI and environmental report | NOT RUN |
| FAB-08 | Reset and continuity | version/epoch and reference state | NOT RUN |
| FAB-09 | Energy and thermal | facility and endpoint power boundaries | NOT RUN |
| FAB-10 | Training integration | time-to-quality and scaling evidence | NOT RUN |

## 9. 출처
- [Tesla official TTPoE repository](https://github.com/teslamotors/ttpoe), README의 2024년 공개 설명 및 공개 tree.
- [Ultra Ethernet Consortium](https://ultraethernet.org/), 공개 표준화 생태계 참고.
- [Tesla SI & Robotics](https://www.tesla.com/SI), 회사의 custom hardware/low-level software 방향.
- [기존 Cortex·Dojo 분석](테슬라CortexDojo반도체공장_tesla-compute-infrastructure2026.md).

정확한 프로토콜 성능·호환성·기능 안전·현재 배포는 확인되지 않았다. 독립적인 simulation을 실제 네트워크 제품 benchmark로 바꾸어 기록하지 않는다.
