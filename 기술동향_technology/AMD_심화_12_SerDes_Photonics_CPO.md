# AMD 기술 심화 12 — SerDes PHY, GTY/GTM2, Ethernet PCS, 광통신과 Co-Packaged Optics
> 2026-12-28 공개 자료 기반 독립 engineering review. 내부 analog IP의 회로·파라미터·실물 시험 결과가 아니다. AMD의 공개 transceiver data 및 2025년 Enosemi 인수 발표를 분리해 읽는다. 정상 링크 설계/계측의 일반 원리와 교육 계산만 다룬다.
> 선행: [PCIe 및 XDMA](AMD_심화_02_AdaptiveSoC_PCIe.md), [SI/RAS](AMD_심화_03_DPU_RAS_Confidential_Computing.md), [PCIe 6/CXL](AMD_심화_07_PCIe6_CXL_UCIe.md).

## 1. AMD transceiver 제품군을 세대와 분리해 이해하기
2026-11-11 개정 UG1556 2026.2 [1], UG1192 [2] 및 AM017 [3] 기준:
| transceiver | 공개 line-rate 범위/최대 | 특징 |
|---|---|---|
| GTR (UltraScale+ MPSoC) | 최대 6 Gb/s | PS와 주변장치 연결 |
| GTH (UltraScale+) | 0.5–16.375 Gb/s | NRZ serial I/O |
| GTY (Versal) | 1.2–32.75 Gb/s | 지원 NRZ 연결 |
| GTYP (Versal) | GTY의 상위 호환 계열 | PCIe Gen5 지원 제품 |
| GTM (Versal) | 9.5–112 Gb/s의 불연속 지원 범위 | NRZ/PAM4, ADC 기반 RX |
| GTM2 (Versal Premium Gen2) | 1.25–112.84 Gb/s | NRZ/PAM4, Gen6 대상 |
모든 package, speed grade, protocol에서 최고 속도를 지원하는 것은 아니다. AM017의 GTM PAM4 지원 구간은 19–29,38–58,76–112 Gb/s로 기재되어 있다. nominal line rate와 protocol lane rate, useful payload를 구분한다. AX7015B의 7-series GTP를 최신 GTM과 동일한 기능으로 보지 않는다.

## 2. SerDes는 아날로그와 디지털의 경계다
~~~mermaid
flowchart LR
 D["Parallel data"] --> P["PCS: encoding / scrambling"]
 P --> T["TX serializer + driver"]
 T --> C["Package / PCB / connector / cable"]
 C --> R["RX front end / equalization"]
 R --> L["Clock recovery + deserialization"]
 L --> U["PCS: alignment / decoding"]
 U --> M["Protocol / application"]
 K["Reference clock / PLL"] -.-> T
 K -.-> L
~~~
PMA/PCS의 경계는 protocol 및 IP에 따라 세부 구성이 다르다. PMA는 serial signal 변환과 수신 timing, PCS는 code block, alignment, scrambling 등의 역할을 맡는 일반 구분이다. MAC은 Ethernet frame semantics를 처리한다. PCIe와 Ethernet이 같은 transceiver family를 사용하더라도 동일 PCS/protocol을 사용하는 것은 아니다.

### 2.1 Unit Interval, baud와 bit rate
UI=1/symbol_rate. NRZ는 1 bit/symbol, PAM4는 2 bits/symbol.
- 6.25 Gb/s NRZ: 6.25 GBd, UI=160 ps.
- 32.75 Gb/s NRZ: UI≈30.534 ps.
- 112 Gb/s PAM4: 56 GBd, UI≈17.857 ps.
112 Gb/s를 112 GBd로 혼동하면 jitter/UI 계산이 2배 틀어진다. bit rate는 line coding/FEC 오버헤드 전후 정의를 기록한다.
가상의 1 ps rms timing jitter는 6.25 GBd에서 0.00625 UI, 56 GBd에서 0.056 UI. 이를 total jitter 또는 BER margin으로 직접 바꾸지 않는다. RJ/DJ 분포 및 measurement bandwidth, clock source가 필요하다.

## 3. Channel: insertion loss, return loss와 crosstalk
| 지표 | 해석 | 계측 |
|---|---|---|
| S21 | 전달 경로의 frequency-dependent attenuation/phase | VNA |
| S11 | 입력 반사 | VNA |
| NEXT/FEXT | 인접 경로에서의 coupling | 다중 포트 S parameter |
| TDR | impedance discontinuity 위치 | TDR / scope |
| Eye | sample timing/voltage distribution | scope/BERT/지원 IP |
S parameter는 reference impedance, reference plane, de-embedding fixture 및 measurement frequency에 의존한다. 20log10 amplitude ratio와 10log10 power ratio를 혼동하지 않는다. 예를 들어 동일 impedance에서 amplitude가 .25배라면 약 -12.04 dB, power는 .0625배다. channel의 loss는 frequency마다 다르며 단일 숫자로 waveform을 복원할 수 없다.
신호 반사의 단순 모델 Γ=(ZL−Z0)/(ZL+Z0). 가정 Z0=100 Ω differential, ZL=120 Ω이면 Γ≈0.0909, return loss=-20log10(|Γ|)≈20.83 dB. 실제 고속 differential pair에는 mode conversion, discontinuity, connector 및 termination network가 포함된다.

### 3.1 Intersymbol interference (ISI)
channel impulse response가 여러 symbol interval에 퍼지면 이전/다음 symbol의 영향이 현재 sample에 나타난다. 간단한 discrete-time channel y[n]=x[n]+0.25*x[n−1]에서 이전 symbol이 ±1이면 현재 symbol의 sample이 ±.25 이동한다. 실제 analog equalizer의 모델은 아니다. timing alignment와 noise가 별도로 영향을 준다.

## 4. AMD GTM의 ADC-based receive architecture
AM017의 RX equalizer [4] 및 CDR [5]는 analog CTLE/AGC, ADC, digital FFE/DFE 및 recovered timing 구조를 설명한다. 공개 자료를 기반으로 아래와 같이 책임을 정리한다.
~~~mermaid
flowchart LR
 I["Received analog waveform"] --> C["CTLE"]
 C --> G["AGC"]
 G --> A["ADC"]
 A --> F["Digital FFE"]
 F --> D["DFE / decision"]
 D --> O["Recovered data / downstream"]
 D -. "phase information" .-> R["CDR tracking"]
 R -. "sampling phase control" .-> A
 P["LCPLL / phase generation"] -.-> R
~~~
- CTLE(Continuous-Time Linear Equalizer): 주파수별 channel loss를 보완하는 analog filter. noise도 영향을 받는다.
- AGC: 수신 신호의 amplitude를 적절히 정규화.
- FFE: 과거/미래에 대응하는 sample tap을 선형 조합하여 ISI를 줄이는 digital filtering.
- DFE: 이전 decision을 이용해 post-cursor 영향 완화. wrong decision의 propagation 가능성.
- CDR: incoming data와 sampling phase/frequency를 정렬하는 feedback system.
- PLL: clock generation 및 phase relationship 제공. Versal GTY/GTYP의 LCPLL/RPLL sharing은 quad/dual 구조에 따라 다르다.[1][2]
실제 GTM 내부 tap 수, coefficients, loop bandwidth 및 adaptation algorithm을 임의로 추정하지 않는다. 본 모델은 예제 신호의 산술이며 실제 장치의 receiver tuning recipe가 아니다.

### 4.1 교육용 equalization 실험
x[n]∈{-1,+1}, y[n]=x[n]+.25*x[n−1], noiseless 및 known initial state 0. 이전 decision이 맞다면 z[n]=y[n]−.25*x_hat[n−1]로 원 신호를 복구한다. companion Python은 모든 8-bit sequence에서 이 모델의 복원을 확인한다. 실제 link equalization은 noise, precursor/postcursor, quantization, channel variation, adaptation stability, clock offset, error propagation을 포함해야 한다.

## 5. Ethernet PHY와 FEC
~~~mermaid
flowchart LR
 A["Ethernet MAC frames"] --> B["PCS encoding / alignment"]
 B --> F["FEC where specified"]
 F --> P["PMA / SerDes lanes"]
 P --> C["Copper or optical medium"]
 C --> R["RX lane recovery / deskew"]
 R --> D["FEC / PCS decode"]
 D --> M["MAC frame integrity"]
~~~
Ethernet의 MAC rate, aggregate physical lane rate 및 useful application goodput는 다르다. 100G/400G/800G는 여러 lane 구성과 modulation/FEC 옵션이 있다. AMD 제품 페이지 [6]의 GTY/GTM과 module compatibility는 해당 protocol IP와 board, optics 및 rate를 확인해야 한다.
64b/66b의 coding efficiency=64/66=96.97%. 가상 4 lanes×25.78125 Gb/s×64/66=100 Gb/s. 추가 FEC, alignment markers, protocol framing, interpacket gap은 별도이다. 모든 100G Ethernet profile이 이 단순 계산을 사용하는 것은 아니다.
FEC는 codeword의 정해진 오류를 정정하고 잔여 오류를 검출하는 체계다. corrected codeword count, uncorrectable codeword count, pre-FEC BER 및 post-FEC BER를 같은 단위로 비교하지 않는다. CRC 정상과 application data correctness는 별개.

## 6. Clock-domain crossing, elastic buffers와 lane deskew
서로 다른 reference clocks의 ppm 차이는 시간이 지날수록 buffer occupancy에 누적될 수 있다. 가정 nominal 100 Mwords/s에서 producer +50 ppm, consumer -50 ppm이면 rate difference 10,000 words/s. rate compensation이 없고 headroom 1000 words라면 약 .1 s 후 한계. 실제 link의 clock compensation/elastic FIFO에는 skip symbol, recovered clock, clock-domain constraints 등 protocol-specific 조건이 있다.
Multi-lane link는 lane별 propagation skew를 보정해야 한다. 한 lane이 느리거나 lock을 잃으면 단순 합산 bandwidth와 실제 available throughput이 달라진다.
검증은 지원 configuration에서 lane identity, alignment, lock transition, sequence, counters 및 full workload data integrity를 확인한다. privileged register나 보호 장치를 변경하는 절차는 포함하지 않는다.

## 7. Copper versus optical: 전기적 데이터 이동의 한계를 넘는 기술
AMD는 2025-05-28 Enosemi 인수에 관한 공식 글 [7]에서 차세대 AI system의 photonics 및 co-packaged optics 역량을 확장한다고 밝혔다. 이것은 2026년 12월 특정 Helios SKU의 CPO 출하를 증명하는 근거가 아니다.
~~~mermaid
flowchart LR
 H["Compute / switch ASIC"] --> E["Short electrical interconnect"]
 E --> T["Optical engine: driver + modulator"]
 L["Laser source"] --> T
 T --> F["Fiber"]
 F --> R["Photodetector + receiver"]
 R --> D["Remote ASIC / switch"]
~~~
실리콘 포토닉스는 optical waveguide, modulator, photodetector, coupling 및 control을 반도체 패키지/칩 수준에서 통합하는 기술군이다. laser source의 위치/재료와 electrical driver/TIA integration은 구현마다 다르다.
| 구조 | 특징 | trade-off |
|---|---|---|
| DAC copper | 짧은 link, electrical signaling | reach, high-frequency loss |
| Pluggable optics | 교체 가능한 module, electrical host link | host PHY reach, module power/cooling |
| Near-package optics | electrical path 단축 목표 | integration complexity |
| CPO | optical engine을 ASIC package 가까이 결합 | thermal/repair, optical alignment, fiber management |
광통신이 latency를 무조건 줄이는 것은 아니다. electrical conversion, modulation, DSP/FEC, fiber propagation 및 network queuing을 모두 고려한다.
가상 100 m fiber, group index 1.47, c=299,792,458 m/s이면 one-way propagation≈0.490 us. RTT propagation은 약 .981 us; transceiver/DSP/switch/application latency는 별도.

### 7.1 Optical power budget의 기본
가상의 optical link: launch 0 dBm, fiber/connector 합산 3 dB loss, receiver sensitivity -8 dBm이라면 received -3 dBm, nominal margin 5 dB. 실제 receiver sensitivity는 modulation, BER target, FEC, wavelength, aging 및 temperature에 의존한다. 이 숫자는 AMD optical module 사양이 아니다.
Power efficiency는 단순 pJ/bit와 system energy/useful payload를 분리한다. 800 Gbit/s, 가상 5 pJ/bit라면 4 W component energy rate. laser, control, cooling 및 FEC overhead를 포함하지 않는다.

## 8. Engineering validation matrix
| ID | 요구 | evidence |
|---|---|---|
| SER-01 | supported rate/lane/protocol | versioned configuration and negotiated state |
| SER-02 | stable reference clock | approved lab clock measurement |
| SER-03 | channel characterization | calibrated VNA/TDR and reference plane |
| SER-04 | RX recovery | lock/alignment, supported telemetry |
| SER-05 | lane traffic | known pattern, exact transmitted bits and error counts |
| SER-06 | FEC/link counters | pre/post definitions and intervals |
| SER-07 | sustained application | golden bytes, throughput, temperature |
| OPT-01 | optical link budget | actual module/fiber specs and calibrated power |
| OPT-02 | deployment reliability | thermal/aging/repair, approved qualification |
| OPT-03 | rack workload | collective and link recovery evidence |
모든 실물 계측은 장비와 제품이 허용하는 정격/안전 절차를 따른다. optical fiber를 눈으로 보거나 임의로 laser를 구동하는 시험은 하지 않는다. BER confidence 계산은 [심화 6](AMD_심화_06_DFT_Manufacturing_Validation.md)을 참고한다. 이 문서에서 신규 실물 link/optical 검증은 수행하지 않았다.

## 9. 보유 보드에서 검증 관점 재사용
AX7015B의 GTP/IBERT와 PCIe Gen2 x2 경험은 신호 무결성, lock, BER denominator, data integrity의 기본을 학습하는 데 적합하다. 최신 PAM4, GTM2, 800G/CPO의 실제 동작을 검증했다고 주장할 수는 없다. GTP와 지원 tool/version 및 physical channel 범위 내의 test 결과를 별도로 유지한다.
[공통 Python 모델](amd_edge_models.py)은 baud/UI, simple DFE, reflection, encoding, optical budget, fiber propagation 및 clock drift만 검산한다.

## 참고 자료
1. [UG1556 2026.2 Transceivers](https://docs.amd.com/r/en-US/ug1556-power-design-manager/Transceivers)
2. [UG1192 Versal Portfolio Transceivers](https://docs.amd.com/r/en-US/conversion-methodology/Versal-Portfolio-Transceivers)
3. [AM017 GTM Features](https://docs.amd.com/r/en-US/am017-versal-gtm-transceivers/Features)
4. [AM017 RX Equalizer](https://docs.amd.com/r/en-US/am017-versal-gtm-transceivers/RX-Equalizer)
5. [AM017 RX CDR](https://docs.amd.com/r/en-US/am017-versal-gtm-transceivers/RX-CDR)
6. [AMD High Speed Serial](https://www.amd.com/en/products/adaptive-socs-and-fpgas/technologies/high-speed-serial.html)
7. [AMD Enosemi acquisition and co-packaged optics — 2025-05-28](https://www.amd.com/en/blogs/2025/amd-acquires-enosemi-to-accelerate-co-packaged-optics-innovation.html)

**결론:** 고속 링크의 목표는 높은 line rate만이 아니라 physical margin, corrected/uncorrected errors, deterministic application behavior, 전력, 열, 교체 가능성의 공동 최적화다. Copper, pluggable optics, CPO의 selection은 실제 deployment evidence에 따라 판단해야 한다.
