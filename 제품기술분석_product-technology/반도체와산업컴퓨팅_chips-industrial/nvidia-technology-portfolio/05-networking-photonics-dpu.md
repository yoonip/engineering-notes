# 05. Spectrum-X Photonics·CPO·BlueField·DOCA: 네트워크 제품 설계 검토

기준일 2026-12-28. 기존 Rubin rack 리뷰와 달리 optical/electrical component 및 NIC/DPU software boundary를 중심으로 분석한다. 실제 광통신 장비 시험은 하지 않았다. [목차](README.md).

## 1. 제품화의 근거

NVIDIA는 COMPUTEX/GTC Taipei 2026에서 Spectrum-X Ethernet Photonics의 생산 확대를 보고했다 [N1]. 협력 범위는 TSMC silicon photonics 제조, SPIL packaging/assembly/test, TFC laser modules 및 Foxconn switch integration이다. 제조사의 생산 상태 발표이며 실제 공급량, 수율, 고객 장애율을 독립적으로 확인한 것이 아니다.

Spectrum-X 공개 제품 페이지 [N2]는 800G switch, 광통신 switch의 co-packaged optics, ConnectX 계열 SuperNIC 및 network observability를 설명한다. 전통 pluggable 방식 대비 MTBI 15배, latency 10% 감소, power efficiency 5배라는 수치는 해당 업체의 비교 조건에 의존한다. 시설 전체 또는 GPU 성능에 그대로 적용하지 않는다.

## 2. Optical link 구조

~~~mermaid
flowchart LR
    A[Switch ASIC / electrical SerDes] --> B[Electrical channel]
    B --> C[Optical engine: modulator / receiver]
    C --> D[Fiber]
    D --> E[Remote optical engine]
    E --> F[Remote switch ASIC]
    L[Laser source and optical distribution] --> C
    T[Thermal / telemetry / calibration] -.-> C
~~~

Pluggable optics는 front-panel module과 ASIC 사이의 고속 electrical channel이 상대적으로 길 수 있다. CPO는 optical engine을 switch ASIC에 가깝게 배치하여 일부 전기적 경로의 손실과 power cost를 줄이는 접근이다. 실제 optical engine, laser 배치 및 fiber 연결은 SKU별 문서를 따른다.

| 항목 | Pluggable optics | CPO |
|---|---|---|
| 전기 채널 | module까지 board 경로 | ASIC 인접 배치 |
| 광부품 교체 | module 단위로 쉬울 수 있음 | 구조별 serviceability 고려 |
| 열 | module/faceplate | optical engine과 ASIC 열 상호작용 |
| 제조 | 개별 모듈 및 switch | package optical-electrical assembly |
| 설계 이점 후보 | 성숙 공급망, 모듈 교체 | electrical loss 및 density 개선 |
| 주요 검증 | module interoperability | integrated test, optical coupling, thermal |

CPO가 모든 용량·거리·운영환경에 경제적인 것은 아니다. field repair strategy, connector cleanliness, laser lifetime, factory test coverage, spare switch policy를 함께 검토한다.

## 3. Link budget와 energy-per-bit

Optical power는 dBm, loss는 dB로 표시하는 경우가 많다. 단순 link budget은 transmitter power − total loss − receiver sensitivity로 margin을 계산한다. 실제 specification에는 wavelength, modulation, FEC, dispersion, aging 및 temperature 조건이 필요하다.

가상의 Tx 0 dBm, loss 5 dB, Rx sensitivity −8 dBm이면 received −5 dBm, margin 3 dB. 이는 실제 Spectrum-X optical spec이 아니다. 이 예에서 추가 aging/connector loss 4 dB를 고려하면 margin은 −1 dB가 된다. 실제 부품 선택 및 광설비 운전은 승인된 데이터시트와 전문가 시험을 따른다.

Energy/bit = P / R. 가상의 8 W 모듈, 800 Gb/s one-way nominal rate → 10 pJ/bit. [코드](portfolio_models.py)의 실행 결과다. 광원, gearbox, switch ASIC, FEC, fan/CDU, 양방향 트래픽을 포함하는지 정해야 한다. 실제 CPO 전력의 주장 또는 측정치가 아니다.

| 조건 | 가상 power | 가상 rate | energy/bit |
|---|---:|---:|---:|
| A | 8 W | 800 Gb/s | 10 pJ/bit |
| B | 4 W | 800 Gb/s | 5 pJ/bit |
| C | 8 W | 400 Gb/s | 20 pJ/bit |

총 port rate가 아닌 실제 useful payload goodput을 분모로 쓰면 값은 더 높을 수 있다.

## 4. Electrical SerDes, PAM4, FEC, optical validation

PAM4는 네 개 amplitude level로 symbol당 2 bit를 나타낸다. 동일 bit rate에서 NRZ보다 symbol rate를 낮출 수 있으나 level separation, noise, linearity, equalization에 더 민감할 수 있다. link specification의 raw rate, encoding 및 overhead를 확인한다.

~~~mermaid
flowchart LR
    A[Digital data] --> B[Encoding and FEC]
    B --> C[SerDes / equalization]
    C --> D[Electrical / optical channel]
    D --> E[Receiver decision]
    E --> F[FEC decode]
    F --> G[Payload integrity]
~~~

| 관측 | 의미 | 한계 |
|---|---|---|
| eye diagram | waveform margin | fixture and probe bandwidth |
| jitter | time variation | distribution and measurement bandwidth |
| pre-FEC BER | correction 이전 오류 추정 | device counter definition |
| post-FEC BER | correction 이후 남은 오류 | burst / rare event |
| corrected codewords | correction activity | goodput 및 error distribution과 별도 |
| uncorrectable codewords | recovery 실패 관측 | 상위 계층의 retry/drop 정책 |
| optical power | transmitter/receiver diagnostics | calibration, wavelength |
| thermal sensors | component temperature | hotspot and location |

검증 순서 제안: inventory → link bring-up → nominal throughput/correctness → approved temperature and traffic envelope → sustained measurement → field diagnostics. 레이저 장치 내부 작업 및 광섬유 직접 검사, 운영 네트워크 오류 주입은 자격 있는 담당자와 제조사 절차가 필요하다.

## 5. NIC vs DPU vs switch

| 장치 | 위치 | 역할 |
|---|---|---|
| ConnectX | server NIC/SuperNIC | high-throughput data movement, RDMA, telemetry |
| BlueField | DPU | infrastructure processing, Arm control, data-path acceleration |
| Spectrum-X | Ethernet switch ecosystem | fabric switching, congestion/telemetry features |
| Quantum InfiniBand | InfiniBand networking ecosystem | fabric for HPC/AI, different protocol/configuration |
| DOCA | software SDK/runtime | supported networking/storage/security/data movement offload |

RDMA는 remote memory operations를 제공하는 data movement 방식이며 application의 권한 관리, memory registration, ordering, transport contract가 여전히 필요하다. CPU copy path가 감소할 수 있지만 GPU memory와 system memory 간 동기화가 사라지는 것은 아니다.

~~~mermaid
flowchart TB
    H[Host CPU / application] --> M[Host memory]
    G[GPU / device memory] --> N[NIC data path]
    M --> N
    D[BlueField Arm / infrastructure services] --> N
    N --> S[Fabric switch]
    S --> R[Remote authorized endpoint]
    O[Management and telemetry] -.-> D
~~~

DOCA는 device discovery, capabilities, HW offload를 abstraction으로 제공한다 [N3,N4]. API 지원 여부, firmware/driver, library versions, CPU architecture 및 DPU mode를 pin한다. 인증·격리·암호화 기능은 제품화 검증과 정책 적용이 필요하며 이 문서에서는 보안 우회나 제3자 네트워크 테스트를 다루지 않는다.

## 6. Read-only lab inventory example

자신이 관리하거나 명시적으로 허가 받은 host에서 다음 상태를 확인할 수 있다. 설치되지 않은 도구나 unsupported fields는 UNAVAILABLE로 기록한다. 실제 명령 실행은 NOT_RUN이다.

~~~bash
lspci -nn
ip -brief link
rdma link
ethtool --version
nvidia-smi topo -m
~~~

NIC port counters, link speed, FEC state, topology와 firmware는 지원 장치의 공식 admin tool을 이용해 수집한다. public log에는 IP, MAC, serial 등 식별자를 필요에 맞게 마스킹한다.

## 7. 시스템 검증 matrix (제안)

| ID | 영역 | 요구 증거 |
|---|---|---|
| N01 | device discovery | expected BDF and supported capabilities |
| N02 | boot/firmware | supported version matrix |
| N03 | link | negotiated speed and link events |
| N04 | optical | approved power, margin and temperature |
| N05 | error accounting | pre/post FEC and frame integrity |
| N06 | memory movement | independent data compare |
| N07 | throughput | payload vs raw rate |
| N08 | latency | percentiles and message sizes |
| N09 | congestion | controlled approved testbed, queue statistics |
| N10 | offload | reference software path equivalence |
| N11 | isolation | approved isolation test and evidence |
| N12 | topology | inventory, redundant path and common dependencies |
| N13 | serviceability | replacement/recovery evidence |
| N14 | long duration | link flap, error trends and thermal state |
| N15 | manufacturing | optical coupling, assembly, test traceability |

## 8. 엔지니어링 결론

Optical integration의 경쟁력은 장거리/고속 data transport를 더 효율적으로 만드는 데 있지만, 수율, 광원, 열, serviceability 및 firmware interoperability가 함께 해결되어야 한다. 제품 page의 15× MTBI/5× 효율이 실제 현장 전체로 전달되는지 독립 자료는 확보하지 못했다. 검증의 핵심은 바이트 무결성과 실제 delivered bandwidth, latency, 전력 경계를 같은 test manifest에 남기는 것이다.

## 원문
- [N1] [GTC Taipei 2026 / Spectrum-X Photonics production](https://blogs.nvidia.com/blog/nvidia-gtc-taipei-computex-2026-news/)
- [N2] [Spectrum-X Ethernet](https://www.nvidia.com/en-us/networking/spectrumx/)
- [N3] [DOCA SDK architecture, version 3.5.0](https://networking-docs.nvidia.com/doca/archive/3-5-0/doca-sdk-architecture)
- [N4] [DOCA software framework](https://developer.nvidia.com/networking/doca)
