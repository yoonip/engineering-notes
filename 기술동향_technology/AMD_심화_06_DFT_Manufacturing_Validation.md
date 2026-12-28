# AMD 기술 심화 6 — 제조·DFT·신뢰성·계측·Post-Silicon 검증 방법론
> 2026-12-28 공개 자료 기반의 독립 engineering leadership review. AMD의 공식 품질 정책과 일반 반도체 시험 이론을 분리한다. 내부 test program, 공정 parameter, 고객 불량률, 실제 장비 시험 결과는 공개 근거 없이 주장하지 않는다.
> [GPU runtime](AMD_심화_04_ROCm_Compiler_GPU_Runtime.md) · [메모리 및 펌웨어](AMD_심화_05_DRAM_Firmware_Platform.md)

## 1. 설계 검증·실리콘 검증·제조 시험을 분리한다

AMD의 공개 품질 자료 [1][2][3]는 DFM, DFT, DFR, phase gate, wafer sort 및 assembled final test, reliability qualification, supplier monitoring을 설명한다. 이 접근은 좋은 chip design을 반복 생산할 수 있는 product로 바꾸기 위한 것이다. AMD의 내부 gate 명칭이나 정량 threshold는 공개 자료로 확인하지 않는다.

~~~mermaid
flowchart TD
 A["System requirements / architecture"] --> B["RTL / IP verification"]
 B --> C["Physical implementation / DFM / DFT"]
 C --> D["Tape-out / wafer fabrication"]
 D --> E["Wafer sort / known-good die"]
 E --> F["Assembly / package"]
 F --> G["Final test / characterization"]
 G --> H["Post-silicon system validation"]
 H --> I["Reliability qualification / product release"]
 I --> J["Volume monitoring / customer return"]
 J --> K["Failure analysis / corrective action"]
 K --> A
~~~

실제 기업에서 단계는 병렬로 진행되며 reliability sample, engineering sample, production sample은 구분된다. Post-silicon validation은 단순히 ATE test를 반복하는 작업이 아니다. OS, drivers, workload, board, power/thermal, link, recovery와 기능 간 상호작용까지 확인한다.

| 단계 | 관점 | 대표 evidence |
|---|---|---|
| Pre-silicon verification | RTL/IP/spec correctness | assertion, scoreboard, formal, simulation coverage |
| Physical verification | 제조 가능한 layout과 timing | STA, DRC/LVS, extraction, IR/EM |
| Wafer sort | die 수준의 제조 결함 screening | test pattern, site, die/wafer map |
| Final test | assembled package와 bin | parametric/functional test, lot trace |
| Characterization | 동작 margin과 분포 이해 | PVT, performance, sample statistics |
| Post-silicon validation | 실제 system scenario의 정확성과 성능 | boot, firmware, workload, trace, RAS |
| Qualification | 정의된 환경과 수명 조건 적합성 | stress test, sample/lot, failure analysis |
| Field monitoring | 실제 운영 중 품질 | RMA, error telemetry, corrective action |

## 2. DFM: Design for Manufacturability

DFM은 회로가 nominal 조건에서만 동작하는 것을 넘어 공정 variation, layout pattern, package assembly와 test 가능성까지 고려한다. AMD는 공개 자료에서 manufacturing risk, 공정 규칙, wafer qualification, 다중 die의 timing 및 package 특성 평가를 강조한다.[1] 아래는 업계 일반 개념이다.

| 영향 | 설계 검토 | 검증 증거 |
|---|---|---|
| Lithography / layout | spacing, density, via, pattern sensitivity | foundry-qualified rule check |
| Process variation | transistor speed/leakage 분포 | corner/statistical characterization |
| Interconnect | RC, coupling, IR drop, electromigration | extracted timing, power integrity analysis |
| Package | warpage, thermal coupling, joint integrity | mechanical/thermal/electrical qualification |
| Multi-die | die pairing, interface continuity, clocking | known-good die 및 package-level test |

공정 노드 이름을 transistor physical gate length와 동일시하지 않는다. 제조 비용 및 yield는 process, die size, mask, wafer utilization, binning, packaging, screening과 공급 조건에 의존한다. 공개 자료에 없는 AMD의 process yield는 추정하지 않는다.

## 3. DFT: Design for Testability

칩 내부에는 외부 pin에서 직접 접근할 수 없는 logic state가 많다. DFT는 제조 결함의 관측성과 제어성을 향상시키기 위한 구조다.

~~~mermaid
flowchart LR
 A["Test pattern / ATE"] --> B["Supported test interface"]
 B --> S["Scan chains / test controller"]
 S --> L["Logic under test"]
 L --> C["Capture / response"]
 C --> M["Expected signature comparison"]
 B --> R["Memory BIST / approved memory test"]
 R --> M
 M --> P["Pass / fail / diagnostic evidence"]
~~~

### 3.1 Scan, ATPG, boundary scan
- Scan chain: 순차 logic의 상태를 test mode에서 관측·제어하기 쉽게 연결한다.
- ATPG(Automatic Test Pattern Generation): 정의된 fault model에 대해 검출 pattern을 생성한다.
- Stuck-at fault model: node가 0/1에 고정된 것처럼 모델링한다. 실제 모든 물리 결함을 나타내는 것은 아니다.
- Transition fault model: 신호 전이 지연 문제를 대상으로 한다.
- Boundary scan: board-level I/O 연결의 검사 및 관측을 위한 표준화된 접근이다.
- MBIST: memory-specific test sequence 및 controller를 통해 memory cell/decoder 등 결함을 검출하는 방식이다.

Fault coverage = detected target faults / 정의한 target fault population. 예시 target 10,000 중 9,700 검출이면 97%. 전체 제품의 실제 물리 결함을 97% 검출한다거나 field failure rate가 3%라는 뜻이 아니다. untestable/excluded/aborted fault의 분모를 문서화해야 한다. 실제 AMD scan path, ATPG pattern, 제조 test mode는 공개되지 않는 부분을 다루지 않는다.

### 3.2 BIST의 장점과 한계
내부 test engine이 정해진 pattern을 생성하고 signature를 비교하면 외부 pin의 bandwidth 제한을 줄일 수 있다. 그러나 BIST가 모든 mode와 system interaction을 검증하는 것은 아니다. memory test 알고리즘에는 stuck-at, transition, coupling 등 다양한 fault model이 있으며 구현별 검출 범위가 다르다.
교육용 검증 모델은 아래와 같은 test categories를 설계할 수 있다.
| category | expected evidence |
|---|---|
| address / data pattern | expected vs observed |
| alternating values | bit/lane mismatch distribution |
| sequence / dependency | order, count, first mismatch |
| boundary / reset | legal range, expected state |
| long run | total operations, failure timestamp |

이 문서의 Python 실험은 소프트웨어상의 모델이며 hardware test mode 접근, memory 보호 우회 또는 실물 고장 주입을 제공하지 않는다.

## 4. Wafer Sort, ATE, final test, binning

ATE(Automatic Test Equipment)는 digital/analog tester, pin electronics, timing, power measurement, fixture/probe/handler와 test program을 결합해 반복적인 제품 시험을 수행한다. Wafer probing에서는 die의 초기 screening을 하고, assembly 이후에는 package의 전기적 특성 및 기능을 평가한다. 테스트 조건과 temperature grade에 따라 결과가 달라질 수 있다.

~~~mermaid
flowchart TD
 W["Wafer lot"] --> P["Probe and electrical test"]
 P --> D{"Meets die criteria?"}
 D -->|Yes| K["Qualified die for assembly"]
 D -->|No| R["Reject / diagnosis / disposition"]
 K --> A["Package assembly"]
 A --> T["Final test / characterization"]
 T --> B{"Meets supported SKU criteria?"}
 B -->|Yes| S["Bin / traceability"]
 B -->|No| F["Hold / reject / analysis"]
 S --> O["Release / ongoing quality monitor"]
~~~

Binning은 qualified operating conditions에서 performance/power/function 기준을 적용하는 일반적 절차다. 특정 AMD SKU가 어떤 defect, frequency 또는 fuse 정책에 의해 결정된다고 추정하지 않는다. SKU downbin은 제조 결함뿐 아니라 제품 수요와 characterization/qualification 전략에 의존할 수 있다.

### 4.1 Yield의 계산
가정 wafer test 1000 units 중 950 pass, assembly yield .98, final test yield .97이고 단계별 조건부 비율이면 expected final good = 1000×.95×.98×.97=903.07. 기대 수치이지 실제 정수 생산량이 아니다.
칩렛에서는 die-level known-good screening 및 package assembly yield의 관계가 복잡하다. 모든 die가 통과해야 한다는 독립성 가정과 실제 screening 후 assembly 조건을 혼동하지 않는다. 수율 개선과 test escape 감소는 서로 다른 목표다.

### 4.2 False reject와 test escape
- False reject: 실제 사양을 만족하는 제품이 시험에서 fail하는 경우.
- Escape: 사양에 부합하지 않는 제품이 시험에서 pass하는 경우.
- Guardband: 측정 불확실성, variation, aging 등을 고려하여 내부 판정 경계를 정하는 접근.
가정 측정 허용 상한 100, guardband 2이면 내부 acceptance limit 98이라는 모델을 만들 수 있다. 단위와 불확실도 모델 및 고객 요구 없이 실제 제품 threshold로 적용하면 안 된다.
시험의 반복성, fixture variation, calibration drift 및 test time을 함께 분석한다.

### 4.3 PPM과 base rate
10만 출하 중 확인된 불량 3개면 관측 30 PPM. field observation window, 사용량, reporting bias, return disposition을 함께 기록한다. NFF(no fault found) 및 중복 return을 구분한다. 특정 고객의 observed PPM이 전체 제품 population의 실제 불량률이라는 주장은 할 수 없다.

## 5. Reliability engineering: qualification과 수명 모델

AMD 공개 reliability 페이지 [2]에는 HTOL, TCT, HAST, THB, HTS, ESD, latch-up, soft error rate, board-level reliability 등의 시험 유형이 포함되어 있다. 조건·샘플·기준은 제품/표준/qualification plan마다 달라진다.

| 시험 | 목적 | 검토할 evidence |
|---|---|---|
| HTOL | 장시간 동작에서 aging/reliability 평가 | stress condition, time, fail mode |
| TCT | 반복 온도 변화에 대한 package 신뢰성 | cycles, joint/mechanical failure |
| HAST / THB | 습도 및 온도의 영향 | moisture-related failure, conditions |
| HTS | 고온 보관에 따른 영향 | pre/post electrical data |
| ESD | 정전기 스트레스에 대한 내성 | qualified method, acceptance |
| Latch-up | 기생 경로 및 비정상 전류 관련 내성 | authorized qualification results |
| SER | 방사선 등 transient error의 발생률 | cross-section, environment, error model |
| Board-level | solder/interconnect 및 기계·열 조건 | board, fixture, failure analysis |

실제 stress 조건은 안전한 전문 qualification 시설 및 적용 표준에 따른다. 사용자 소유 보드에서 사양 초과 온도/전압/ESD 시험을 임의로 하는 방법은 제공하지 않는다.

### 5.1 Arrhenius acceleration (교육 모델)
Thermally activated mechanism의 acceleration factor:
AF = exp[(Ea/kB) × (1/T_use − 1/T_stress)].
온도는 kelvin, Ea는 eV, kB≈8.61733e−5 eV/K. 가상의 Ea=.7 eV, Tuse=328.15 K, Tstress=398.15 K라면 약 77.45배. 이는 특정 failure mechanism을 가정한 계산이며 실제 제품의 test temperature, activation energy 또는 수명 예측이 아니다. 여러 failure mechanism, voltage, humidity, current density, duty cycle이 섞이면 단일 AF를 일반화하지 않는다. 모델이 일치하는 stress range의 검증이 필요하다.

### 5.2 FIT와 zero failures
FIT = failures per 10^9 device-hours. 일정 hazard와 독립 Poisson model을 가정할 때 1,000,000 device-hours 동안 failure 0개면 단측 95% upper bound = −ln(.05)/1e6 per hour ≈ 2,995.7 FIT.
'0 failures'가 FIT=0을 증명하는 것이 아니다. accelerated equivalent hours를 사용할 경우 valid acceleration model과 failure mechanism 근거가 필요하다. sample selection, censored data, field conditions도 중요하다.

### 5.3 Weibull과 bathtub curve
Weibull hazard는 shape beta에 따라 감소(beta<1), 일정(beta=1), 증가(beta>1)할 수 있다. 초기 불량, random failure, wear-out을 단일 원인으로 해석하면 안 된다. bathtub curve는 대표적인 개념적 설명이며 모든 AMD 제품이 동일 곡선을 갖는다는 의미가 아니다. 충분한 failure data와 confidence interval이 없으면 fitted lifetime을 확정하지 않는다.

## 6. 계측 장비의 관측 범위를 구분한다

| tool | 무엇을 관찰하는가 | 한계 |
|---|---|---|
| DMM | steady voltage/current | 빠른 transient 관측 한계 |
| Oscilloscope | analog waveform, time/voltage margin | bandwidth, probe loading |
| Logic analyzer | digital transaction timing | analog eye/rail noise 미관측 |
| ILA | FPGA 내부 sampling clock에서 digital signal | probe 수, depth, sampling/trigger |
| IBERT | 지원 transceiver의 link status 및 eye/BER 관련 관측 | 해당 transceiver/architecture/설정 범위 |
| BERT | 정의된 pattern에서 bit errors | workload 전체 correctness 아님 |
| VNA | frequency-domain channel properties | fixture/de-embedding |
| XADC | chip sensor 및 지원 analog inputs | sampling, calibration, 온도/전압 정확도 |
| JTAG debugger | 정상 debug interface에서 state/inspection | halted 상태가 timing 변화 가능 |

장비 측정값은 instrument calibration, bandwidth, timebase, probe loading, ground/reference, fixture와 sample rate를 고려한다. 디지털 내부 파형과 물리 wire signal을 혼동하지 않는다.

## 7. Vivado Debug: ILA, IBERT, VIO, JTAG

AMD UG908 2026.1/2026.2 [4][5][6][7][8]은 FPGA 내부 디버그 IP와 serial analyzer를 다룬다. UG908 2026.2의 Versal serial I/O 설명은 일부 GTY transceiver에서 관련 IBERT logic을 통합한 구조를 설명한다. 7-series의 별도 IBERT IP, UltraScale+ in-system IBERT, Versal의 지원 기능을 혼동하지 않는다. 현재 AX7015B에서 사용하는 Vivado/IP version과 해당 device 문서를 우선한다.

~~~mermaid
flowchart TD
 S["User RTL signal / AXI interface"] --> I["ILA probes"]
 I --> B["Capture buffer / trigger"]
 B --> D["Debug hub / JTAG path"]
 D --> H["Vivado Hardware Manager"]
 T["Transceiver / supported IBERT path"] --> H
 X["XADC / board sensors"] --> L["Telemetry log"]
 H --> E["Time-aligned evidence"]
 L --> E
~~~

### 7.1 ILA capture의 해석
가정 100 MHz sampling clock, 4096 samples → 40.96 us capture window (4095 intervals의 timestamp span은 40.95 us). trigger position, pre/post-trigger depth, probe clock domain, sampling gap을 기록한다. non-sampled domain의 glitch나 analog metastability를 직접 보장하지 않는다. 같은 bitstream과 LTX probe map을 사용하고 trigger 조건, signal widths, clock, image hash를 보존한다.

AXI VALID/READY 분석에서 transfer는 둘 다 1인 edge만 count한다. READY가 예상보다 늦는 현상이 protocol violation인지는 source valid/payload stability, FIFO occupancy, slave state, documented latency 및 waveform 전후를 확인해야 한다. 실제 설계가 허용하는 backpressure를 RTL 결함으로 오인하지 않는다.

### 7.2 IBERT / eye / BER
가상의 6.25 Gbit/s single lane에서 60 s 동안 bit error 0이면 raw transmitted bits=3.75e11이라는 단순 가정. BER 95% upper bound 약 7.99e−12. 600 s이면 약 7.99e−13. lock loss, pattern checker count, FEC 여부, lane별 test duration, measured bit count를 기록한다. 링크가 lock되지 않은 시간까지 분모에 넣지 않는다. eye shape은 margin의 시각적 정보이며 장시간 error statistics와 별개다.

### 7.3 XADC
UG480 [9]은 7-series/Zynq-7000의 dual 12-bit, 1 MSPS ADC와 on-chip sensors를 설명한다. sensor conversion 및 정확도는 해당 datasheet와 register mode에 따라 해석한다. 12-bit resolution은 정확도 12-bit를 자동 보장하지 않는다. 가상 1 V full scale이면 이상적 LSB 1/4096≈244.14 uV. 실제 sensor scale 및 calibration과 구분한다.
Soak에서 sensor interval 1 s이면 짧은 droop/temperature transient를 놓칠 수 있다. XADC temperature trend와 external calibrated instruments를 구분하고 clock/throughput/error timeline을 결합한다.

## 8. Vitis HLS와 DFX: FPGA의 소프트웨어화

### 8.1 HLS
UG1399 2026.1 [10]에서 pipeline directive는 가능한 initiation interval(II)을 줄이되 timing/resource constraints를 따른다. C/C++ algorithm을 hardware로 합성하는 것은 동일 CPU binary를 FPGA가 실행한다는 뜻이 아니다.

~~~mermaid
flowchart LR
 C["C/C++ algorithm + testbench"] --> H["HLS scheduling / binding"]
 H --> R["Generated RTL / IP"]
 R --> V["RTL co-simulation"]
 V --> I["Vivado implementation"]
 I --> B["Physical hardware acceptance"]
~~~

예시 loop recurrence가 3-cycle latency이고 distance=1이라면 해당 의존성만 고려해 RecMII≥3. 별개로 cycle당 multiply capacity 2개, iteration마다 5개 multiply가 필요하면 ResMII≥ceil(5/2)=3. II의 lower bound는 둘 중 max. 메모리 port, operation sharing, timing constraint로 실제 II는 더 클 수 있다.
HLS report의 latency/II는 post-route frequency 및 실제 streaming backpressure와 함께 검토한다. C simulation PASS, co-sim PASS, synthesis estimate, timing closure, board test는 별도 결과다.

### 8.2 Dynamic Function eXchange (DFX)
UG909 [11]의 DFX는 static design의 나머지 부분을 유지하면서 특정 reconfigurable region을 지원 partial configuration으로 바꾸는 방식이다. 사용자에게 무조건 무중단 서비스가 보장되는 것은 아니다. static/region interfaces, isolation, state transfer/reset, version compatibility와 reconfiguration time을 고려한다.

~~~mermaid
flowchart LR
 S["Static shell: host/I/O"] <--> I["Region interface / isolation"]
 I <--> A["Reconfigurable module A"]
 I -. "authorized compatible replacement" .-> B["Module B"]
 C["Manifest / compatible configuration"] --> I
~~~

Acceptance: supported static shell와 partial image compatibility, traffic quiescence, in-flight work policy, output validity, state reinitialization, approved recovery. 실제 configuration command 또는 hardware modification은 제공하지 않으며 DFX의 설계 원리와 검증 요구사항을 분석한다.

## 9. 통계적 검증: sample size, distribution, confidence

### 9.1 Failure probability와 observation count
독립 Bernoulli trial에서 N번 모두 성공했을 때 one-sided exact upper bound on failure probability = 1−alpha^(1/N). N=1000, confidence=.95 → 약 .002991 (0.2991%). Poisson 근사 3/N에 가깝다. 1000회 PASS는 실패율 0을 증명하지 않는다. 동일 초기 상태와 shared environment의 반복은 독립 표본이 아닐 수 있다.
제품군 variation을 확인하려면 multiple samples/lots/boards 및 실제 조건 범위를 계획한다.

### 9.2 Latency percentile
평균은 long-tail을 숨길 수 있다. p99는 quantile definition을 명시하고 sample 수와 raw data를 저장한다. 예시 nearest-rank p99는 sorted values의 ceil(.99N)번째 원소. N=100이라면 두 번째 큰 값이며 tail estimate의 분산이 크다. N=10은 p99를 사실상 max로 해석하는 등 제한이 크다.
latency histogram의 bucket, clock source, warmup/steady-state, dropped requests를 함께 기록한다.

### 9.3 DOE(Design of Experiments)
변수를 하나씩 바꾸는 OFAT는 초기 디버깅에 유리하지만 interaction을 놓칠 수 있다. 예를 들어 driver version과 workload queue depth가 동시에 바뀔 때만 오류가 나면 2×2 factorial test가 중요하다. 각 run order를 randomize 또는 block하고 thermal drift를 고려한다.
가상 2×2 response matrix:
| | QD low | QD high |
|---|---:|---:|
| Driver A | 100 | 110 |
| Driver B | 100 | 70 |
QD 효과는 A에서 +10, B에서 −30. difference-in-differences = −40. 실제 AMD 측정값이 아니라 interaction을 이해하기 위한 예시다.

## 10. Validation infrastructure: 증거 기반 자동화

~~~mermaid
flowchart TD
 M["Immutable test manifest"] --> O["Orchestrator"]
 O --> E["Approved device / simulator / local model"]
 E --> L["Raw log / waveform / telemetry"]
 L --> V["Versioned parser / checker"]
 V --> P{"Acceptance decision"}
 P -->|Pass| R["Archive evidence"]
 P -->|Fail| F["Preserve first failure and triage"]
 P -->|Unsupported or missing| H["HOLD / N-A"]
 F --> R
 H --> R
~~~

추천 manifest: test_id, run_id, timestamp, git commit, bitstream hash, firmware and kernel, device inventory, workload input seed/hash, tool version, expected output and tolerance, timeout, observed result, artifact hashes, error evidence, operator/approval where needed.
PASS는 expected result가 확인될 때만 부여한다. timeout이나 실행되지 않은 시험은 HOLD/N-A/FAIL의 정의에 맞게 기록한다. 반복 실행으로 처음 실패를 지우지 않는다.

| gate | 검증 목적 | 차단 조건 |
|---|---|---|
| G0 | environment and identity | wrong image/version |
| G1 | connectivity and safe readiness | device absent, unsupported |
| G2 | golden functional baseline | mismatch/timeout |
| G3 | coverage and stress | incomplete requirement or error |
| G4 | release evidence | missing artifact, unresolved blocking defect |

자동화는 승인된 local hardware/model에서 시험 수행과 evidence 수집을 반복 가능하게 만드는 것이다. 미승인 시스템에 대한 실행, 공격, 비정상 접근이나 위험한 장비 조작을 자동화하지 않는다.

### 10.1 RCA와 8D
AMD manufacturing quality [3]는 supplier monitoring 및 8D 기반 corrective action을 공개적으로 언급한다. 아래는 일반적 8D 구조에 맞춘 교육용 적용 예다.
| 단계 | 실무 결과물 |
|---|---|
| D1 team | owner/관련 subsystem |
| D2 problem | exact expected/observed, scope |
| D3 containment | 보호된 known-good configuration |
| D4 root cause | hypothesis + discriminating test |
| D5 correction | design or software change + rationale |
| D6 validation | regression, independent evidence |
| D7 prevention | requirement/test/process improvement |
| D8 closure | evidence and communication |

Root cause와 trigger condition을 구분한다. DMA data mismatch가 temperature와 함께 나타났다는 상관관계만으로 thermal cause를 확정하지 않는다. RTL, protocol, cache/driver, memory, measurement, workload의 대체 가설을 검토한다.

## 11. 보유 장비와 연계한 향후 실험 설계

| 장비 | 새 실습 방향 | 증거 |
|---|---|---|
| AX7015B | XDMA/AXI workload + ILA/IBERT + XADC timeline | golden CRC, first failure, timestamp |
| Nexys4 DDR | simulation-to-RTL trace agreement, pipeline throughput | scoreboard and timing manifest |
| STM32F767ZI | cache/IRQ/DMA timing, deterministic reference buffer | cycle count, checksum |
| Raspberry Pi 4 | orchestration/latency statistics and manifest | version, log hash |
| ESP32 | time synchronization and reconnect recovery | ordered sensor sequence |

이 표는 신규 실물 시험을 수행했다는 의미가 아니다. 보드의 실제 지원 장치, memory map, design version과 안전 조건에 따라 진행한다. [공통 Python 모델](amd_advanced_models.py)에서는 IID failure bound, FIT, ideal BER, measurement window, HLS recurrence, quantile 및 간단한 factorial interaction을 로컬에서 확인한다.

## 참고 자료
1. [AMD Design and Development — DFM, DFT, DFR](https://www.amd.com/en/corporate/quality/design-development.html)
2. [AMD Reliability qualification](https://www.amd.com/en/corporate/quality/reliability.html)
3. [AMD Manufacturing Quality](https://www.amd.com/en/corporate/quality/manufacturing.html)
4. [UG908 2026.1 design debugging](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging/Debugging-the-Design)
5. [UG908 2026.1 logic analyzer](https://docs.amd.com/r/2026.1-English/ug908-vivado-programming-debugging/Using-Vivado-Logic-Analyzer-to-Debug-the-Design?contentId=yofbPbomZzGHqv5GRgrdVQ)
6. [UG908 2026.1 IBERT](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging/IBERT)
7. [UG908 2026.2 Versal serial I/O debugging](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging/Versal-Serial-I/O-Hardware-Debugging-Flows?contentId=Mo1~6EOASwAJBZmfW1tdtQ)
8. [UG908 2026.2 Debug Hub](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging/Debug-Hub)
9. [UG480 XADC overview](https://docs.amd.com/r/en-US/ug480_7Series_XADC/XADC-Overview?section=XREF_92113_X_Ref_Target)
10. [UG1399 2026.1 HLS Pipeline](https://docs.amd.com/r/2026.1-English/ug1399-vitis-hls/Pipeline?contentId=A~a0IaKemWgbZ2XhTWy1Dg)
11. [UG909 2026.1 DFX](https://docs.amd.com/r/en-US/ug909-vivado-partial-reconfiguration/Introduction-to-Dynamic-Function-eXchange)

**결론:** 설계 검증, wafer/final test, characterization, system validation, reliability qualification, field monitoring은 서로 대체할 수 없다. 기술 리더는 test 수가 아니라 요구사항의 coverage, measurement validity, failure evidence 및 release risk를 관리해야 한다. 공개 AMD 품질 문서가 확인해 주는 원칙과 본 문서의 독립적 계산/제안을 구분한다.
