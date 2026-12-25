# 03. SerDes·SI/PI·전력·PVT·GPU·시스템 검증

[실습실 목차](README.md) · [전체 도구 목록](../검증도구와실행환경_validation-toolchain.md)

## 1. 최초 전원 인가: 소프트웨어보다 먼저 보는 것

전용 보드의 회로도, 전원 tree, rail sequencing, 허용 전압, 최대 전류, connector pinout 및 ESD 보호를 확인한다. 예시 도식은 실제 AX7015B 회로도가 아니다.

~~~mermaid
flowchart LR
  PSU["전원공급기 / current limit"] --> PMIC["PMIC / regulators"]
  PMIC --> R["rail voltage/current"]
  R --> SOC["SoC"]
  CLK["ref clock"] --> SOC
  RESET["reset supervisor"] --> SOC
  SOC --> UART["UART"]
  SOC --> JTAG["JTAG"]
  S["scope / DMM / current probe"] -.-> R
~~~

| 계측기 | 무엇을 측정 | 처음 확인할 사항 |
| --- | --- | --- |
| DMM | DC voltage, resistance(무전원 등 적절한 조건) | range, ground/reference, probe |
| 전원공급기 | 공급 전압, 전류 제한 | board 사양, current limit |
| 오실로스코프 | rail ramp, reset timing, transient, clock | bandwidth, probe loading, trigger |
| 전류 프로브 / shunt + digitizer | 시간에 따른 current | calibration, bandwidth, burden |
| 로직 분석기 | UART/SPI/I2C digital pattern | logic threshold, sample rate |
| VNA | S-parameter | SOLT/TRL 등 해당 calibration, reference plane |
| BERT | 패턴 오류, 실제 bit count | rate, PRBS, lock, stress 조건 |

일반 GPIO/MCU의 저속 로직 분석기로 PCIe Gen2 이상의 analog eye를 측정할 수 없다. scope의 높은 sample rate만으로 analog bandwidth가 충분한지도 알 수 없다. 장비 연결 전 ground 방식과 절연 요구를 확인한다.

## 2. SerDes 링크 검증: PRBS, BER, eye

Serializer는 병렬 데이터를 serial stream으로 변환하고 Deserializer는 수신 stream을 복원한다. CDR, reference clock, equalizer와 채널 손실/반사/잡음이 link margin에 영향을 준다.

~~~mermaid
flowchart LR
  P["PRBS generator"] --> TX["TX / driver / pre-emphasis"]
  TX --> C["PCB · connector · cable"]
  C --> RX["RX · EQ · CDR"]
  RX --> B["checker / bit errors / lock"]
~~~

PRBS7/PRBS31은 결정적인 pseudo-random sequence이며 주기와 패턴 특성이 다르다. 두 가지가 동일한 스트레스 조건을 만든다고 가정하지 않는다. 정확한 polynomial, inversion, bit ordering, lane rate는 양쪽 설정을 맞춘다.

### IBERT를 실제로 사용할 때

1. FPGA part, 지원 GT 종류, IP 및 Vivado release를 고정한다. AX7015B는 실제 장착 FPGA 및 exposed lanes를 보드 사양에서 확인한다. Zynq-7000의 GTP/7-series에는 해당 IBERT IP를 선택한다.
2. PLL/reference clock, reset sequence, lane/loopback 및 실제 채널 연결을 확인한다.
3. pattern 종류와 속도, TX/RX 설정, checker lock 상태를 저장한다.
4. error counter를 기준 상태에서 기록하고 승인된 측정 기간 동안 실제 bits/errors/lock transitions를 수집한다.
5. error-free 구간, lock loss, counter reset/wrap을 구분한다.
6. eye scan의 grid, dwell/BER threshold, lane, clock/온도, IP 버전을 보존한다.

internal loopback, near-end/far-end loopback, 외부 채널은 시험 범위가 다르다. FPGA의 내부 digital eye scan은 자체 sampler의 margin 정보이며 외부 calibrated scope 또는 compliance BERT와 동일하지 않다.

### BER 상한을 계산해 보기

오류가 하나도 관측되지 않아도 실제 BER이 0이라는 뜻은 아니다. N개의 독립 Bernoulli bit 시험에서 0 error일 때 confidence C의 단측 상한은 1-(1-C)^(1/N)이다. 95%에서는 큰 N에 대해 약 3/N이다. burst error, correlation, lock loss, 잘못된 실제 bit count가 있으면 단순 통계 모델의 가정이 깨진다.

~~~bash
python3 lab.py ber 3750000000000
~~~

6.25 Gbit/s를 600초 동안 끊김 없이 실제 checker가 검사했다고 가정한 N=3.75e12 예시의 결과:

~~~
{"errors": 0, "bits": 3750000000000, "confidence": 0.95,
 "ber_upper": 7.988619396140783e-13}
~~~

이 숫자는 실측한 사용자 장비의 새 결과가 아니라 수학 계산 예제이다. 실측 report에서는 checker가 보고한 실제 bit 수와 오류 수를 사용한다. zero-error 결과에만 위 함수가 적용된다.

### eye 및 jitter의 해석

eye가 넓으면 일반적으로 timing margin이 크고 높으면 voltage margin이 큰 경향이 있다. 단, 측정 방식, threshold, pattern, EQ, termination과 BER 조건에 따라 달라진다. deterministic jitter와 random jitter의 모델 및 jitter decomposition은 장비/표준 설정을 확인한다. 제품 compliance 기준은 실제 적용 protocol revision의 시험 절차를 따른다.

## 3. 전력과 전원 무결성

전압과 전류를 동시에 측정하면 instantaneous power P(t)=V(t)I(t), energy는 시간 적분이다. 평균 전압 곱하기 평균 전류가 항상 평균 전력과 같지는 않다(전압과 전류의 동시 변동). rail별 측정과 시스템 전체 입력 전력은 범위가 다르다.

| 시험 | 관찰 | 도구 |
| --- | --- | --- |
| idle baseline | idle state, rail current, temperature | DMM/SMU/power analyzer, hwmon |
| workload | 처리량과 전력의 동시 변화 | workload + power meter + timestamp |
| transient | 급격한 부하 변화에서 droop/overshoot | scope + 적합한 probe |
| thermal soak | 온도 상승 및 throttle | thermocouple, chamber, hwmon |
| low-power exit | sleep/wake latency, rail/clock/reset | scope + event trace |
| energy per task | 같은 처리 작업당 joule | 동기화된 power sampling |

예를 들어 input 12 V에서 0.40 A를 안정적으로 읽었으면 해당 입력 지점의 전력은 4.8 W이다. 이 값은 CPU core 전력만을 의미하지 않으며 PMIC 효율 및 다른 장치를 포함할 수 있다. XADC는 지원 FPGA의 내부 센서 관측에 유용하지만 모든 전원 rail의 전류를 직접 측정할 수 있는 것은 아니다.

~~~bash
# 지원 Linux 시스템에서 읽기 위주
ls /sys/class/hwmon
ls /sys/class/powercap 2>/dev/null
sensors
cpupower frequency-info
~~~

온도 센서별 측정 위치와 단위(millidegree 등), sampling rate, update interval을 확인한다. RAPL/powercap 지원은 플랫폼에 따라 다르며 counter wrap을 처리해야 한다. 외부 전력 측정과 OS telemetry를 별도 출처로 기록한다. 전압/클록 정책을 임의 변경하지 않는다.

## 4. PyVISA / SCPI: 계측기 자동화의 최소 시작

VISA는 장비 통신 계층, SCPI는 지원 계측기가 해석하는 명령 규약, PyVISA는 Python에서 VISA를 사용하는 라이브러리다. 장비별 명령과 transport/termination이 다르다.

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pyvisa pyvisa-py
~~~

지원 VISA backend, 운영체제 권한과 USB/LAN/GPIB 드라이버가 필요하다. 실제 기기에 연결하기 전 official programming guide를 읽는다. 목록에 표시되는 자원과 연결 승인된 자원이 같다는 확인 없이 open/query하지 않는다.

~~~python
# 읽기 위주 식별 예. 설치/연결이 필요한 장비 예시이며 여기서 실행하지 않음.
import pyvisa

resource = "TCPIP0::192.0.2.10::inst0::INSTR"  # 문서용 주소, 실제 승인 자원으로 교체
rm = pyvisa.ResourceManager()
try:
    print(rm.list_resources())
    with rm.open_resource(resource) as inst:
        inst.timeout = 3000  # ms
        # *IDN?을 지원하는 장비인지 먼저 확인한다.
        identity = inst.query("*IDN?").strip()
        print(identity)
finally:
    rm.close()
~~~

일반 장비 query가 모든 장비에서 부작용이 없다고 가정하지 않는다. 상태/오류 큐 read가 값을 지울 수 있고 read/trigger timing도 다르다. *RST, *CLS, OUTP ON/OFF, voltage/current/frequency setter 등의 명령은 시험 자원을 바꾸므로 자동 실행하지 않는다. 실제 automation에는 장비 ID allowlist, limits, readback, resource lock, timeout, failure cleanup과 독립 보호 회로가 필요하다.

## 5. PVT·shmoo: 조건에 따른 margin 찾기

PVT는 process, voltage, temperature다. process 차이는 여러 실리콘 개체/lot 데이터가 있어야 평가할 수 있다. 단일 FPGA 보드의 온도 변화는 ASIC process variation 시험을 대체하지 못한다.

아래 표는 가상의 frequency-temperature shmoo이다. 실제 규격이나 안전 범위가 아니다.

| 가상 온도 / frequency 단계 | F1 | F2 | F3 | F4 |
| --- | --- | --- | --- | --- |
| T1 | PASS | PASS | PASS | FAIL |
| T2 | PASS | PASS | FAIL | FAIL |
| T3 | PASS | PASS | FAIL | FAIL |
| T4 | PASS | FAIL | FAIL | BLOCKED |

한 점의 PASS 기준을 먼저 정의한다: 정확성, error count, deadline, link lock, 센서 정상 및 dwell time. BLOCKED는 미측정이며 FAIL이나 PASS로 채우지 않는다. 시험점마다 nominal baseline, sweep direction, 온도 안정화 시간, 주파수 실제 readback, 전압 측정 지점 및 board ID를 저장한다. 과전압/과온도 범위를 넘지 않는다. marginal point는 승인된 안전 범위 내 반복으로 확인하며 단 한 번의 성공을 양산 margin으로 해석하지 않는다.

## 6. GPU/NPU/AI accelerator validation

GPU/NPU 검증은 연산 결과뿐 아니라 command queue, DMA, interrupt, memory isolation, compiler/runtime, power/thermal, error recovery를 확인하는 시스템 검증이다. 다음은 NVIDIA/AMD/Intel 등의 공개 도구 예이며 임의의 Tesla ASIC에서 실행할 수 있다는 뜻이 아니다.

~~~bash
# NVIDIA 드라이버와 지원 GPU가 있을 경우
nvidia-smi
nvidia-smi --query-gpu=name,temperature.gpu,power.draw --format=csv
# CUDA app 및 지원 toolkit이 있을 때
compute-sanitizer --tool memcheck ./cuda_app
# 지원 ROCm 설치의 경우
rocminfo
# 실행 가능한 accelerator가 없는 경우 CPU reference로 비교 로직을 먼저 확인
~~~

출력 비교는 dtype, rounding/quantization, tolerance, tensor shape, NaN/Inf 정책을 고정한다. 간단한 Python reference의 예:

~~~python
import math

def compare_scalar(expected, observed, atol=1e-5, rtol=1e-4):
    if not math.isfinite(expected) or not math.isfinite(observed):
        return False  # 이 예시는 non-finite 결과를 모두 실패로 정의
    return abs(observed - expected) <= atol + rtol * abs(expected)

print(compare_scalar(1.0, 1.00001))
print(compare_scalar(1.0, 1.2))
~~~

이는 단일 값의 reference 비교 방법이며 GPU나 NPU에서 실행한 결과는 아니다. 실제 검증기는 모든 output element를 검사하고, shape/dtype을 엄격하게 대조하며, first mismatch/max absolute error/relative error 등을 보고한다. tolerance는 임의로 넓히지 말고 제품 정확도 사양에서 정한다.

## 7. 장시간 시스템·회복·RAS

soak은 지정 조건에서 오랜 시간 반복 동작을 관찰한다. 반복 횟수만큼 각 iteration의 결과가 실제로 존재해야 한다. 누적 에러, timeout, first fail, reboot count, temperature max/min, link retraining, throughput drift 및 watchdog을 기록한다.

- 정상 부하: DMA, network, CPU workload와 device-specific test의 혼합.
- 복구: 승인된 reset domain, cold/warm boot, driver reload, link recovery를 개별 시험.
- 에러 처리: 실제/모델 fault injection을 분리. UE, watchdog, firmware panic, timeout 상황의 안전 상태/복구 결과를 명시.
- 전원 중단/열 스트레스: 전용 장비와 전용 저장장치, 안전 범위/자동 보호, 복구 절차가 있는 경우에만 수행.

Soak이 1회 통과했다고 특정 reliability 목표나 field failure rate를 입증한 것은 아니다. 시험 시간, unit 수, 독립성/환경 등 통계 조건이 필요하다.

## 8. ATE, SLT, OSAT, DFT, Failure Analysis

| 분야 | 실제 사용 환경 | 일반 보드에서 연습할 수 있는 것 |
| --- | --- | --- |
| Scan / ATPG | DFT 설계, pattern, scan access, 전문 도구 | shift register 및 boundary scan 개념, 모델 |
| MBIST/LBIST | silicon 내장 test controller / 설계 사양 | 패턴/판정/실패 로그 모델, 실제 지원 IP가 있는 경우 해당 test |
| ATE | tester, pin electronics, load board, socket, program | 데이터 파서, bin/yield 통계, ATE 결과 형식 이해 |
| SLT | 실제 제품 workload, handler/fixture, 자동 시험 시스템 | 보드 기반 system-level functional stress; 양산 SLT라고 주장하지 않음 |
| OSAT | package/assembly/test 제조 환경 | package/test 단계 및 결과 분석의 이해 |
| FA | 승인된 실물 분석, 현미경/SEM/FIB/X-ray 등 | root-cause report와 논리적 isolation, 실제 물리 분석은 별도 |

개발 보드로는 실제 양산 ATE의 pin-level timing, device handler, wafer/lot correlation, actual defect localization을 대체할 수 없다. 테스트 데이터 모형과 실제 양산 데이터는 출처를 구분한다. 회사 내부 DFT access/OTP/보안 상태는 임의 변경하지 않는다.

## 공식 자료 및 적용 범위

[AMD UG908](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging) · [PyVISA 통신](https://pyvisa.readthedocs.io/en/latest/introduction/communication.html) · [Linux hwmon](https://docs.kernel.org/hwmon/) · [Linux powercap](https://docs.kernel.org/power/powercap/powercap.html) · [NVIDIA Compute Sanitizer](https://docs.nvidia.com/compute-sanitizer/ComputeSanitizer/) · [ROCm](https://rocm.docs.amd.com/) · [PCI-SIG](https://pcisig.com/) · [Advantest](https://www.advantest.com/) · [Teradyne](https://www.teradyne.com/).

BER 함수는 실제 host 단위 테스트를 수행했다. 위 실물 계측, power/PVT, GPU/ATE 명령은 공식 도구에 기반한 적용 예시이며 실제 장비 실행 결과가 아니다.
