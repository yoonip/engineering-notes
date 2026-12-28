# Tesla Code Foundations · Bootloader · Linux · OTA · Fleet Telemetry

**2026-12-28 KST · 독립적인 공개자료 기반 엔지니어링 설계 검토.** Tesla 내부 자료, 실제 장비 측정 또는 제품 적합 판정이 아니다. 공식 공개 사실, 회사 주장, 연구 문헌, 설명용 가정을 구별한다. [공통 실험 소스](../tesla-extended-technology-lab.js) · [실행 결과](../tesla-extended-technology-lab-results.json) (72개 교육용 assertion). 제품 시험은 NOT RUN. 실제 차량/외부 시스템 접속·패킷 송신·설정 변경을 수행하지 않았다.

## 1. 공개 자료와 직무 연결
Tesla SI & Robotics 공식 소개에서 Code Foundations는 hardware와 밀접하게 통합된 저수준 소프트웨어, OTA bootloader, customized Linux, 센서의 대량 데이터를 여러 consumer에게 전달하는 memory-efficient code 및 여러 SoC에서의 연산 분배를 개발 대상으로 제시한다. Evaluation Infrastructure는 open/closed-loop 및 HIL 도구를 제시한다. 이 설명은 개발 목표이며 특정 boot chain, processor ISA, cache topology, release process 또는 제품의 검증 완료를 확정하는 자료가 아니다.

공식 GitHub에는 Linux와 Buildroot 소스, Fleet Telemetry reference server가 공개되어 있다. 공개 소스의 특정 branch가 최신 FSD 차량 전체의 실행 코드라는 뜻은 아니다. 실제 차량 image/bootloader/model/keys 및 내부 안전 제어를 확보하거나 분석하지 않았다.

## 2. SoC bring-up에서 application까지
~~~mermaid
flowchart TD
  R[Reset and immutable startup - generic] --> B[Boot firmware]
  B --> M[Clock and memory initialization]
  M --> K[OS kernel and drivers]
  K --> S[Sensor capture / DMA and buffers]
  K --> A[Accelerator runtime]
  S --> P[Application consumers]
  A --> P
  P --> E[Versioned diagnostic evidence]
~~~

일반 SoC boot sequence를 표현한 개념도이다. BootROM, first-stage firmware, trusted boot, bootloader 및 kernel은 플랫폼별로 다르다. U-Boot/UEFI/TF-A/ARM 여부를 Tesla 모든 세대에 단정하지 않는다.

| 계층 | 검증 리더의 핵심 질문 |
| --- | --- |
| Reset / clocks | reset cause와 epoch가 명확하고 초기 동작점이 검증됐는가? |
| DDR | 안정적 초기화 및 golden data integrity가 확보됐는가? |
| Boot firmware | 승인된 image/version의 호환성과 복구 조건이 명확한가? |
| Kernel | IRQ, memory mapping, timer, scheduler 및 driver의 정상 동작인가? |
| DMA and IPC | buffer ownership과 cache visibility가 일관적인가? |
| Runtime | 모델·compiler·firmware version과 resource budget이 맞는가? |
| Application | reference input/output과 end-to-end timing이 검증되는가? |

## 3. OS와 실시간성
Linux는 일반적으로 process/thread, virtual memory, scheduler, interrupt와 driver를 제공한다. 평균 response가 짧다고 deadline이 보장되는 것은 아니다. CPU affinity, priority, blocking, preemption, interrupt handling, memory allocation, cache/TLB behavior, page fault, CPU frequency 및 I/O가 지연에 영향을 미친다. 특정 Tesla 커널 설정·실제 RT scheduler는 비공개이다.

| 지표 | 측정 목적 |
| --- | --- |
| IRQ latency | 발생에서 서비스까지의 시간 |
| Scheduling delay | runnable부터 실행까지 |
| Service time | 실제 작업 시간 |
| End-to-end age | capture부터 소비/표시까지 |
| p99/p999/max | 평균으로 가려지는 tail |
| Coverage | 누락·invalid·unavailable을 별도로 기록 |

센서 producer와 여러 consumer가 데이터 공유할 때 buffer lifetime, version, sequence, epoch, reference count/ownership, memory ordering의 요구를 정의해야 한다. Linux 공개 DMA API의 coherent mapping과 ordering의 차이는 일반적인 참고자료다. 실제 Tesla DMA mapping은 확인되지 않았다.

## 4. OTA 업데이트와 품질 관리
Tesla 공식 지원 페이지는 Wi-Fi 기반 정기 OTA, 단계적 배포, 화면과 앱을 통한 설치 상태 확인을 설명한다. 모든 차량이 같은 시점에 새 버전을 받는 것이 아니다. 실제 Tesla update package, partition scheme, key hierarchy, update rollback 방식은 공개 설명에서 확인할 수 없다.

~~~mermaid
stateDiagram-v2
  [*] --> ExistingVersion
  ExistingVersion --> Candidate: authorized release
  Candidate --> Validated: compatibility and integrity review
  Validated --> Installed: approved installation
  Installed --> Observed: post-install checks
  Observed --> Accepted: reviewed criteria met
  Candidate --> Held: missing requirements
  Observed --> Held: unresolved regression
~~~

이 상태도는 **제안된 release evidence workflow**이지 Tesla의 실제 update state machine이 아니다. 독립 시험에서 manifest, approved image integrity, hardware compatibility, installation result, post-update state, documented recovery를 확인한다. 보안 및 안전 메커니즘의 변경·우회 방법은 다루지 않는다.

## 5. Fleet Telemetry: 외부 서비스와 내부 실시간 제어의 차이
공식 개발자 문서는 소유자 권한을 부여받은 애플리케이션의 data access, vehicle-to-server streaming, configurable data, invalid 값의 존재를 설명한다. Available Data 문서의 500ms vehicle-data 전송 설명과 신호별 change/minimum interval 정책을 구별해야 한다. 외부 telemetry는 내부 actuator나 real-time control signal의 정확한 복제본이 아니다.

~~~mermaid
flowchart LR
  D[Permitted data source] --> V[Authorized telemetry records]
  V --> T[Time / schema / validity processing]
  T --> A[Analytics and quality metrics]
  T --> U[Unknown / unavailable accounting]
  G[Owner permissions and privacy requirements] -.-> V
~~~

실제 API, 차량, 계정에 접속하지 않았다. 공개 repository의 README와 공식 API documentation을 조사했다. 개인 위치·운행 정보의 수집과 보존은 사전 권한, 목적 제한, 데이터 최소화 및 관계 법규를 따라야 한다.

## 6. 실행한 오프라인 telemetry 실험
120초 동안 100ms 단위 가상 신호 1,200개. sinusoid와 1초 transient를 조합했다. 40–45초 구간은 입력 무효, zero-order hold로 최근 관측을 유지하되 3초보다 오래되면 UNKNOWN으로 분류한다. sampling interval을 변경했다. Tesla 실제 signal 또는 수집 정책이 아니다.

| Sample interval s | Valid | UNKNOWN | Coverage | MAE (valid only) | P99 absolute error | P99 age s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 | 1150 | 50 | 95.83% | 1.992 | 6.180 | 0.4 |
| 1 | 1150 | 50 | 95.83% | 4.480 | 12.989 | 0.9 |
| 2 | 1140 | 60 | 95.00% | 10.147 | 49.021 | 1.9 |
| 5 | 713 | 487 | 59.42% | 17.604 | 41.013 | 3 |

~~~mermaid
xychart-beta
  title "Synthetic telemetry sampling: valid coverage (%)"
  x-axis ["0.5s","1s","2s","5s"]
  y-axis "percent" 0 --> 100
  bar [95.83,95.83,95,59.42]
~~~

sampling이 0.5→5초로 느려지면 이 fixture의 coverage는 95.83→59.42%로 변한다. 유효 데이터만 사용한 p99가 비단조적인 이유는 평가 대상이 달라지기 때문이다. invalid와 UNKNOWN을 실제 0 또는 정상 상태로 치환하지 않는다. 외부 telemetry만으로 센서 원시 입력·FSD 지연·안전 상태를 판단하지 않는다.

## 7. Engineering handoff와 RCA
일반적인 first divergence RCA: 독립 기준 입력과 예상 출력 → versioned trace → 최초 불일치 계층 확인 → controlled reproduction → 수정의 paired regression → 독립 review. 원인을 모델, firmware, silicon, clock, memory, display, external analytics로 구분한다. 데이터 누락은 device failure가 아니라 네트워크·sampling·sleep·permission·invalid condition 등 여러 가능성이 있다. 원시 증거가 없으면 HOLD.

## 8. DVP&R
| ID | 시험 | 요구 증거 | Product |
| --- | --- | --- | --- |
| SW-01 | Boot repeatability | approved boot state and version manifest | NOT RUN |
| SW-02 | Reset / resume | epoch and state continuity | NOT RUN |
| SW-03 | IRQ and scheduler | calibrated timing and workload | NOT RUN |
| SW-04 | DMA / IPC | golden data, ownership and completion | NOT RUN |
| SW-05 | Sensor data delivery | integrity and valid coverage | NOT RUN |
| SW-06 | Model runtime compatibility | reference artifacts and outputs | NOT RUN |
| SW-07 | OTA compatibility | authorized release and regression evidence | NOT RUN |
| SW-08 | Post-update recovery | approved recovery criteria | NOT RUN |
| SW-09 | Telemetry quality | coverage, validity, clock and sampling evidence | NOT RUN |
| SW-10 | Privacy / safety review | approved permissions, retention and independent review | NOT RUN |

## 9. 공개 자료 읽기 경로
- [Tesla SI & Robotics](https://www.tesla.com/SI), Code Foundations와 Evaluation Infrastructure.
- [Tesla Linux repository](https://github.com/teslamotors/linux), [Tesla Buildroot repository](https://github.com/teslamotors/buildroot), 공개 코드의 존재 확인(전체 빌드/감사 미실행).
- [Tesla software updates](https://www.tesla.com/support/software-updates), 사용자 측 OTA 절차와 staged rollout.
- [Tesla Fleet API](https://developer.tesla.com/docs/fleet-api/), [Fleet Telemetry overview](https://developer.tesla.com/docs/fleet-api/fleet-telemetry), [Available Data](https://developer.tesla.com/docs/fleet-api/fleet-telemetry/available-data).
- [Official fleet-telemetry repository](https://github.com/teslamotors/fleet-telemetry).
- [Linux DMA API HOWTO](https://www.kernel.org/doc/html/latest/core-api/dma-api-howto.html), 일반 driver 검증 원칙.

## 10. 학습 및 면접 관점
ARM/SoC boot, DDR bring-up, MMIO/interrupt, DMA, coherency, timestamp, Linux driver, C 언어, HIL, root cause analysis를 연결하면 실제 Code Foundations의 공개 목표와 직접 연결된다. 실제 Tesla 내부 시스템에 대한 경험으로 표현해서는 안 된다.
