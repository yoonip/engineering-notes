# 04. 물리 계측·SerDes·전력·PVT — 숫자에 측정 조건을 붙이는 방법

[목차](README.md) · [분석 코드](evidence.py)

## 1. 장비를 잘 쓰는 것은 무엇인가

| 도구 | 무엇을 관찰 | 꼭 기록할 조건 |
| --- | --- | --- |
| DMM | DC 전압·전류/저항 | range, connection, powered/unpowered |
| Oscilloscope/MSO | 시간 파형, rise/fall, ripple, reset | probe, bandwidth, sampling, trigger |
| Logic analyzer | digital state / protocol decode | threshold, sample rate, capture |
| BERT | PRBS error / bit count | rate, lock, pattern, TX/RX 설정 |
| VNA | S-parameter | calibration, reference plane, fixture |
| TDR | 임피던스 불연속 | reference plane, propagation |
| SMU/power meter | rail current/voltage/energy | range, sample time, compliance |
| thermal chamber/thermocouple | 환경 및 위치별 온도 | dwell, sensor location, limits |

보드 접지/전압/절연/프로브 최대 입력, 측정점 및 safe operating range를 먼저 확인한다. scope probe가 회로를 loading하거나 ground reference를 잘못 연결할 수 있다. 별도 교육용 계산과 실제 전기 측정을 구분한다.

## 2. ILA, RTL 시뮬레이션, external analyzer

~~~mermaid
flowchart LR
  T["RTL simulation"] --> S["simulated waveform"]
  F["Implemented FPGA"] --> I["ILA sampled digital signals"]
  F --> P["Physical pins / serial channel"]
  P --> O["Scope / BERT / protocol analyzer"]
~~~

ILA는 구현된 FPGA 내부 신호를 sample clock에서 캡처한다. 시뮬레이터의 VCD/FSDB/WDB는 모델 결과다. ILA는 analog eye, actual rail current 또는 전체 transaction의 모든 cycle을 자동 제공하지 않는다. trigger, depth, clock domain 및 sampled window를 저장한다.

AXI W channel에서 valid=1, ready=0이면 해당 payload와 valid가 다음 cycle까지 유지되어야 한다(해당 reset 조건 적용). ready가 늦게 들어오는 것은 규약 위반이 아니다.

~~~bash
python3 evidence.py axi examples/axi.csv
~~~

예제는 cycle 3에서 valid=1,ready=0,data=0x4567이고 cycle 4에 handshake하면서 data가 0x4568로 바뀌어 위반을 발견한다. cycle 4의 위반을 검출하고 handshake 수 2를 보고한다. capture 끝의 stall은 이후 cycle이 없어 unresolved로 남긴다. gap이 있는 capture는 연속 cycle 검사에 사용할 수 없다. 전체 AXI protocol checker, ID ordering, burst address, response, reset assertion/deassertion 검증이 아니다. 실제 capture의 field widths와 unknown X/Z, clock domain을 전처리에서 확인한다.

## 3. SerDes: link bring-up → PRBS → margin

Serializer/Deserializer, PLL, CDR, reference clock, channel, equalization 및 receiver sampler의 동작 조건을 구분한다. PLL lock과 CDR lock, checker lock이 모두 동일 상태라는 가정은 금지한다. PRBS generator/checker polynomial, inversion, bit order를 맞추고 실제 checker가 검사한 bit/error count를 기록한다.

| 시험 | 측정 내용 | 한계 |
| --- | --- | --- |
| 내부 loopback | 지정 내부 경로의 PRBS | 외부 PCB/connector 미포함 가능 |
| 외부 loopback | 실제 연결된 channel | fixture와 케이블 영향 |
| protocol traffic | 제품 protocol 기능 | 특정 electrical margin 별도 |
| eye scan | sampler 기반 margin 또는 scope eye | tool/BER 조건 및 calibration 차이 |
| stress BER | 특정 jitter/noise/rate 조건 | 실제 시험 시간/비트 수 필요 |

AMD의 UltraScale/UltraScale+용 In-System IBERT와 7-series용 IBERT IP는 다르다. AX7015B는 실제 FPGA part와 GTP/lane 연결을 확인하고 해당 release의 7-series GTP 문서를 사용한다. 모든 AMD device에서 같은 Tcl property나 IP를 사용하지 않는다. IBERT 설정을 바꾸면 link 상태가 달라질 수 있어 전용 실험에서만 수행한다.

## 4. 무오류 BER 상한

0 error를 관측했다고 BER=0을 입증한 것은 아니다. 독립·정상적 Bernoulli 오류 모델에서 실제 N bit를 검사했다면 confidence C에 대한 단측 상한은 1-(1-C)^(1/N)이다.

~~~python
from evidence import ber_zero
print(ber_zero(3750000000000))
~~~

6.25 Gbit/s × 600초 = 3.75e12 bit는 checker가 전 구간 lock을 유지하며 실제 해당 수만큼 검사했다고 가정한 계산 예시다. 95% 상한은 약 7.99e-13이다. 목표 BER 1e-12에 95% zero-error 기준으로 필요한 N은 대략 2.996e12 bit. 실제 카운터, downtime, resets, overflow, burst correlation을 확인한다. multiple lanes의 결과는 lane별 및 합산의 통계 가정을 분명히 구분한다.

## 5. VNA / TDR / eye 분석

S11은 입력 반사, S21은 forward 전달 특성의 복소 S-parameter이다(정의된 port/reference impedance). insertion loss의 부호 표기 관행을 확인한다. calibration 및 de-embedding을 하지 않은 fixture 결과를 die channel 자체라고 부르지 않는다. eye width/height, jitter, noise, mask, BER criterion, clock recovery, EQ 설정과 instrument bandwidth가 서로 연결된다.

실무 도구: Keysight ADS/FlexDCA, Ansys HFSS/SIwave, Siemens HyperLynx, Cadence Sigrity, Tektronix DPOJET, Anritsu BERT, Rohde & Schwarz VNA/scope. 모델 결과와 실제 측정은 별도 source로 기록한다. 공개 Touchstone 분석은 scikit-rf를 사용할 수 있으며 실제 보드 S-parameter 파일이 있어야 물리 측정에 근거한 분석이 된다.

## 6. 전력과 에너지 계산

~~~mermaid
flowchart LR
  A["time-aligned V,I samples"] --> P["P(t)=V(t)I(t)"]
  P --> E["integrate over duration"]
  E --> J["energy J / mean W"]
~~~

~~~bash
python3 evidence.py power examples/power.csv
~~~

예제: 0/1/2초에서 V=2, I=1/2/3 A. power는 2/4/6 W이고 trapezoid 적분은 8 J, mean 4 W이다. 실제 rail 전압·전류가 동시 sampling되지 않았으면 시간 정렬/측정 오차를 평가한다. 최대 샘플 전력은 순간 peak를 보장하지 않는다. sample 간 transient는 누락될 수 있다. 시스템 input power, rail power, CPU/GPU telemetry/RAPL, XADC 전압 및 온도는 범위가 다르다. XADC만으로 전체 rail current를 실측했다고 쓰지 않는다.

| workload | 비교 방법 |
| --- | --- |
| idle | 안정화 시간, background activity, idle state, temperature |
| sustained | throughput, power, thermal throttle 동기 기록 |
| burst | scope/current probe bandwidth, trigger, droop |
| sleep/wake | reset/clock/IRQ wake time, state retention |
| energy/task | 같은 작업량 및 accuracy, 동일 측정 경계 |

## 7. PVT와 shmoo

process는 실제 제품 sample/lot 변화, voltage는 지정된 rail 및 측정점, temperature는 chamber/board/die 측정 위치를 정의한다. 단일 FPGA 온도 sweep는 ASIC process variation qualification이 아니다.

~~~bash
python3 evidence.py shmoo examples/shmoo.csv
~~~

분석기는 같은 point의 여러 결과를 합산한다. FAIL이 하나라도 있으면 FAIL, FAIL 없이 BLOCKED/NOT_RUN이 있으면 INCOMPLETE, 나머지는 PASS로 분류한다. 이 규칙은 **제출된 데이터의 행**에만 적용한다. 계획 grid에서 행 자체가 없는 경우까지 자동 검출하지 않으므로 expected plan과 join하여 누락을 확인한다. 각 point의 safe operating range, dwell time, actual readback, sweep direction, workload, repeat count, result criterion이 필요하다. 장비가 없으면 수치와 안전 한계를 임의로 만들지 않는다.

## 8. PyVISA·SCPI 실습의 경계

~~~python
# 장비 없이 mock backend를 사용하는 예; PyVISA-sim 별도 설치 필요
import pyvisa
rm = pyvisa.ResourceManager("@sim")
try:
    print(rm.list_resources())
finally:
    rm.close()
~~~

실제 계측기에서는 승인된 resource string, model/serial identity, command reference, timeout, termination, VISA backend, expected units를 확인한다. query라도 error queue를 소비하는 등의 side effect가 있을 수 있다. *RST, output enable, voltage/frequency/current 변경은 안전 범위와 독립 보호 장치 및 cleanup이 확보되지 않으면 실행하지 않는다. host process timeout은 계측기의 출력이 꺼졌음을 보증하지 않는다.

## 9. ATE/SLT/DFT/FA 연계

ATE의 pin electronics, load board, contact/socket, pattern, timing, parametric limits, bin/site/lot과 시스템 workload 기반 SLT의 결과를 실제 unit ID로 correlation한다. MBIST/LBIST/scan/ATPG controller 접근은 설계/테스트 권한과 사양이 필요하다. SEM/FIB/X-ray/SAM/emission microscopy는 승인된 시료와 전문 장비·전문가가 필요하다. 일반 FPGA 실습에서 제조 수율, 실제 scan coverage, ASIC ATE 결과를 만들어냈다고 주장하지 않는다.

공식 자료: [AMD UG908 In-System IBERT](https://docs.amd.com/r/2026.1-English/ug908-vivado-programming-debugging/In-System-IBERT), [AMD transceiver debug](https://docs.amd.com/r/en-US/conversion-methodology/Transceiver-Debug), [Linux hwmon](https://docs.kernel.org/hwmon/), [powercap](https://docs.kernel.org/power/powercap/powercap.html), [PyVISA](https://pyvisa.readthedocs.io/), [scikit-rf](https://scikit-rf.readthedocs.io/), [PCI-SIG](https://pcisig.com/).

실행 확인은 제공된 CSV와 BER 함수의 호스트 분석이다. 실제 ILA, IBERT, BERT, scope, power/chamber/ATE는 미실행.
