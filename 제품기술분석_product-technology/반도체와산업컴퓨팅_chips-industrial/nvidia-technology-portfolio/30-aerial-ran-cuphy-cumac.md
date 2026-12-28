# 30. NVIDIA AI Aerial·cuPHY·cuMAC: GPU 기반 5G/6G RAN 신호처리

기준일 2026-12-28. 공개 NVIDIA Aerial SDK documentation 기반 독립 communications design review. 실제 RF 송수신, 이동통신망 접속, commercial base station 또는 Aerial SDK 실행은 NOT_RUN. 합성 baseband simulation에 한정한다. [목차](README.md).

## 1. RAN은 어떤 시스템인가

RAN(Radio Access Network)은 무선 access를 담당하는 system이며, 일반적인 분해에서는 central/distributed/radio unit과 baseband processing의 경계를 구분한다. 실제 3GPP/O-RAN deployment에 따라 split과 구성은 달라진다.

~~~mermaid
flowchart LR
    A[Core network] --> B[Central Unit]
    B --> C[Distributed Unit / scheduler]
    C --> D[PHY/baseband processing]
    D --> E[Radio Unit]
    E --> F[Authorized radio test environment]
~~~

NVIDIA Aerial SDK는 accelerated computing을 RAN의 일부 PHY/MAC 및 development workflow에 적용한다 [1–3]. Aerial Sense(ISAC 응용)와 RAN baseband processing은 서로 연관되지만 동일 제품 기능은 아니다.

| component | 개념 |
|---|---|
| cuPHY | accelerated physical-layer processing |
| cuMAC | supported MAC scheduling/processing components |
| pyAerial | Python-facing research/validation workflow |
| test tools | documented simulated/test interfaces |
| CPU/GPU platform | control and accelerated processing resources |

지원 release의 PHY channels, deployment configuration, hardware and fronthaul requirements는 공식 documentation을 확인한다. Proprietary code/field configuration을 추정하지 않는다.

## 2. Physical layer baseband graph

~~~mermaid
flowchart LR
    A[Information bits] --> B[Channel coding]
    B --> C[Symbol mapping]
    C --> D[Waveform construction]
    D --> E[Synthetic channel model]
    E --> F[Receiver / demapping]
    F --> G[Decoding]
    G --> H[Bit/reference comparison]
~~~

이 그래프는 일반적인 통신 신호처리 교육 모델이며 실제 NVIDIA PHY의 모든 channel/operation 또는 radio protocol을 구현하지 않는다.

| operation | 검증 |
|---|---|
| encoding | known input/reference bits |
| modulation | symbol constellation and normalization |
| FFT/IFFT | scaling, indexing and numerical error |
| channel estimation | synthetic known channel |
| equalization | output error and stability |
| soft demapping | LLR semantics and sign |
| decoding | BER/BLER reference |
| scheduling | supported workload deadlines |

## 3. 5G numerology와 deadline

Normal CP의 일반적인 nominal slot time 모델: T_slot=1 ms/2^μ. Subcarrier spacing은 기본 15 kHz×2^μ와 관련된다.
| μ | SCS | nominal slot |
|---:|---:|---:|
| 0 | 15 kHz | 1 ms |
| 1 | 30 kHz | 0.5 ms |
| 2 | 60 kHz | 0.25 ms |
| 3 | 120 kHz | 0.125 ms |

이 표는 교육용 timing relation이며 특정 deployed band, CP, frame configuration 또는 제품 지원을 나타내지 않는다. 실제 allowed numerologies와 timing budgets는 applicable specification을 따른다.

μ=2에서 nominal slot 0.25 ms는 [실행 코드](deep_systems_models.py)로 계산했다. 전체 PHY processing이 이 시간 안에 완료되어야 한다고 일률적으로 단정하지 않는다. 실제 scheduling pipeline의 lead time, radio unit boundary, buffering 및 HARQ timing은 system contract에 의존한다.

## 4. QPSK·AWGN 합성 수치 실험

Unit-energy QPSK, independent random bits, ideal AWGN(Additive White Gaussian Noise), hard-decision demapping, 20,000 symbols/40,000 bits, seed=28로 CPU-only Python 실험을 실제 수행했다. 실제 waveform transmission, FEC, OFDM, 5G NR full stack, cuPHY 및 hardware acceleration은 포함하지 않았다.

이론적 ideal QPSK bit error probability: Q(sqrt(2×Eb/N0)) = 0.5×erfc(sqrt(Eb/N0)), Eb/N0는 linear scale.

| Eb/N0 | 실제 합성 BER | 이상적 이론 BER(근사) |
|---:|---:|---:|
| 0 dB | 0.079500 | 0.07865 |
| 3 dB | 0.023625 | 0.02288 |
| 6 dB | 0.002225 | 0.00239 |

40,000 bits의 finite sampling이므로 정확히 이론값이 되지 않는다. 시험은 BER이 0 dB 대비 6 dB에서 감소하는지를 검증한다. 실제 5G link quality나 NVIDIA 제품 성능의 측정값이 아니다.

~~~mermaid
xychart-beta
    title "Synthetic uncoded QPSK BER (CPU-only)"
    x-axis ["0 dB","3 dB","6 dB"]
    y-axis "BER" 0 --> 0.09
    line [0.0795,0.023625,0.002225]
~~~

## 5. Real-time GPU workload의 engineering 문제

PHY는 여러 independent data blocks와 pipeline operations를 병렬화할 수 있다. 그러나 throughput이 충분하더라도 queue, synchronization, host-device movement 또는 kernel launch로 deadline을 초과할 수 있다.

| 지표 | 목적 |
|---|---|
| throughput | processed workload/time |
| per-stage latency | critical-path 분석 |
| P99 / maximum observed | real-time variation |
| deadline miss rate | late tasks/total |
| BER | bit-level correctness |
| BLER | block-level error |
| numerical reference | per-stage output agreement |

BER와 BLER는 block size와 coding에 따라 서로 달라진다. GPU execution duration만으로 full system timing을 승인하지 않는다.

## 6. 검증 단계

1. CPU numerical reference와 fixed seed synthetic vectors 준비.
2. dtype, scaling, FFT normalization, symbol/bit mapping 정의.
3. 동일 input에서 stage-level reference 비교.
4. Supported GPU kernel implementation의 actual timing 측정 계획 수립.
5. Approved closed test environment에서 system integration과 deadline 평가.
6. Field deployment는 별도 승인, regulation, operator acceptance 및 radio qualification을 요구.

이번 작업은 1~2의 교육 모델 및 공개 문서 리뷰만 완료했다. Aerial SDK test vectors나 실물 RAN에서 3~6단계를 수행하지 않았다. 허가 없이 RF 장비를 사용하거나 실제 통신망에 신호를 주입하는 절차는 포함하지 않는다.

## 7. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| RA01 | exact platform | SDK, CPU/GPU/NIC support |
| RA02 | reference | versioned synthetic test vectors |
| RA03 | coding | bit-exact or documented tolerance |
| RA04 | modulation | constellation normalization |
| RA05 | channel | controlled synthetic condition |
| RA06 | FFT | numerical equivalence |
| RA07 | LLR | scaling/sign reference |
| RA08 | decoding | BER/BLER and sample counts |
| RA09 | scheduling | supported timing contract |
| RA10 | pipeline | queue, latency and deadline misses |
| RA11 | long-run | thermal and correctness |
| RA12 | acceptance | approved integration and compliance |

## 원문
- [1] [NVIDIA Aerial SDK documentation](https://docs.nvidia.com/aerial/cuda-accelerated-ran/latest/)
- [2] [NVIDIA Aerial release 26-2 documentation](https://docs.nvidia.com/aerial/cuda-accelerated-ran/26-2/)
- [3] [NVIDIA Aerial release notes](https://docs.nvidia.com/aerial/cuda-accelerated-ran/26-2/release_notes.html)
