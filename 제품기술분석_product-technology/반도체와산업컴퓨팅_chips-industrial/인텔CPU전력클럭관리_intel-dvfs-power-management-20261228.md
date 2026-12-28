# Intel 기술 리뷰 VI-B — DVFS·HWP·P/C-state·RAPL·전력 및 clock management

2026-12-28 기준 공개 Linux kernel 문서와 기존 Intel CPU 기술 분석을 연결한다. 독립적인 silicon/system validation 관점이며 특정 Intel CPU의 내부 전력 controller RTL, proprietary policy 또는 실제 측정 결과가 아니다. 모든 산술 수치는 MODEL이다.

## 1. Power management의 계층

| 계층 | 기술 | 확인 대상 |
|---|---|---|
| transistor | DVFS, leakage, switching | V/f operating point |
| clock | clock gating, PLL, frequency domains | clock stability and transitions |
| core idle | C-states | residency, wake latency |
| active performance | P-states, HWP | performance request and achieved frequency |
| package | shared power and thermal budget | core/GPU/uncore interaction |
| software | intel_pstate, intel_idle, OS policy | configuration, telemetry |
| energy | RAPL/powercap | domain and energy counter |

Clock gating은 switching activity를 줄이며 power gating은 지원 power domain의 supply를 차단하거나 저전력 상태로 전환하는 기법이다. state retention, isolation, reset, clock restart 및 wake transition이 다르다. 실제 product별 clock/power domain과 state sequence는 공개 사양으로 확인한다.

```mermaid
flowchart TD
  W[Workload / OS scheduler] --> H[Performance and idle hints]
  H --> C[Hardware/firmware policy]
  C --> F[Clock and frequency domains]
  C --> V[Voltage and power domains]
  F --> L[Core / uncore / graphics]
  V --> L
  L --> T[Temperature, power, utilization]
  T --> C
  T --> E[Supported OS telemetry]
```

개념적 closed loop. 실제 Intel controller 구현이나 proprietary control algorithm은 아니다.

## 2. DVFS와 race-to-idle

Pdyn≈αCV²f. voltage를 1.0→0.8로 낮추고 f를 3→2.4GHz로 줄인다고 가정하면 Pdyn ratio=0.64×0.8=0.512. 동일 cycle 수와 CPI라는 가정이면 실행 시간 ratio=1.25, dynamic energy ratio=0.64. leakage 및 fixed platform power가 있으면 total energy ratio는 달라진다.

MODEL: 작업 high mode 1s×50W=50J, low mode 1.5s×35W=52.5J. 전체 평균 전력이 낮아도 작업당 에너지가 더 높다. 동일 2s observation window에 idle 5W를 추가하면 high=55J, low=55J. task-completion energy와 common-window energy를 구별해야 한다.

| 평가 목적 | 지표 |
|---|---|
| performance | time-to-solution |
| energy efficiency | J/job, J/token |
| real-time | p99/deadline |
| battery | Wh over representative duty cycle |
| thermal | sustained temperature/frequency |
| integrity | reference result across transitions |

## 3. HWP와 intel_pstate

Linux [P1]은 intel_pstate의 active/passive mode, Hardware-managed P-states(HWP), performance preference 및 CPUFreq interface를 설명한다. HWP가 활성화되면 CPU가 성능 상태를 선택하고 OS/driver가 제약 또는 선호를 제공하는 구조다. active mode의 powersave 이름을 generic CPUFreq powersave와 동일한 동작으로 해석하지 않는다.

P-state는 단순한 고정 주파수 숫자보다 넓은 성능 상태 표현이다. requested frequency, reported frequency, actual cycle counts, effective work rate, turbo residency를 구분한다. 높은 frequency가 항상 낮은 latency를 의미하지 않는다. memory-bound workload는 DRAM/LLC/uncore 영향을 크게 받는다.

### 3.1 P-state qualification

- supported platform inventory, firmware and kernel version.
- active/passive policy 및 HWP 지원 여부 기록.
- identical workload에서 supported OEM power modes 비교.
- frequency/residency, completed work, package/wall energy, temperature.
- response to burst vs long load, CPU scheduling and migration.
- multiple cores/accelerators active: shared power budget and fairness.
- transitions 중 functional output correctness, timeout 및 error telemetry.

전압/전류 제한, MSR, firmware를 임의 변경하거나 thermal/power protections를 비활성화하지 않는다. 공식 operating modes에서 정상 workloads를 비교한다.

## 4. C-states: idle power와 wake-up latency

Linux intel_idle [P2]은 idle management subsystem에서 CPU 모델 및 firmware에 따라 C-state를 제공하며 MWAIT 기반 low-power state 선택을 설명한다. core C-state와 package C-state는 다를 수 있다. 개별 core가 idle이어도 다른 core/device의 활동 때문에 package가 deep idle에 진입하지 못할 수 있다. C1 demotion 같은 firmware behavior는 선택된 idle request와 실제 residency가 다를 수 있음을 보여준다.

MODEL: shallow idle power 8W, deep idle 2W, 추가 진입/복귀 energy 0.012J. break-even idle interval=0.012/(8−2)=0.002s=2ms. 1ms idle에서는 추가 energy가 절감보다 크고 10ms idle에서는 이득 가능. wake latency 및 deadline cost는 따로 고려한다. 실제 Intel C-state transition energy가 아니다.

```mermaid
stateDiagram-v2
  [*] --> Active
  Active --> ShallowIdle: no runnable work
  ShallowIdle --> DeepIdle: supported policy and opportunity
  ShallowIdle --> Active: wake
  DeepIdle --> Active: supported wake
```

state diagram은 일반화된 모델. 실제 processor-specific state, wake source, power sequence, implementation을 대체하지 않는다.

## 5. Turbo, power limits 및 transient

Turbo behavior는 workload, power/thermal/current limits, active core count 및 product policy에 의존한다. PL1/PL2, time-window, package power limits의 의미는 해당 processor/platform manual을 확인한다. mobile과 server, OEM performance profile을 동일한 값으로 처리하지 않는다. TDP/base power와 순간 소비전력을 혼동하지 않는다.

MODEL: 10s benchmark 중 2s 동안 100W, 8s 동안 50W → energy 600J, 평균 60W. 100W peak가 지속 power를 의미하지 않고 평균 60W가 transient 요구를 나타내지도 않는다. sample interval, sensor response time 및 package vs wall scope를 기록한다.

## 6. RAPL와 에너지 계측

Linux powercap [P3]은 power zones와 subzones, energy counter, range 및 constraints를 sysfs에 노출할 수 있다. RAPL의 energy_uj 값은 누적 에너지이며 순간 전력이 아니다. 모든 CPU/OS에서 동일 domain과 권한이 제공되지는 않는다. package와 그 하위 domain을 합산하면 중복 집계할 수 있다. 시스템 wall meter는 PSU, DRAM, fans, devices까지 포함할 수 있다.

Pavg=(E_after−E_before)/Δt. microjoule counter를 joule로 바꾼다. counter가 wrap될 수 있으므로 documented maximum range를 사용하고, interval에 wrap이 1회 이하라는 전제가 필요하다.

MODEL: E_before 990000000µJ, E_after 10000000µJ, counter range 1000000000µJ, elapsed 0.5s. single wrap 가정 delta=20000000µJ=20J →40W. counter reset/driver rebind와 wrap은 별도로 구분한다.

### 6.1 읽기 전용 Python 예제 (미실행)

아래는 관리자가 사용 권한을 부여한 Linux test system에서 선택된 RAPL zone의 energy counter만 읽는 예제이다. 권한이 없거나 driver/zone이 없으면 HOLD. power limits를 변경하지 않는다. sysfs가 실제 제공하는 경로 및 zone 이름을 공식 문서에서 먼저 확인한다.

```python
from pathlib import Path
import time

zone = Path("/sys/class/powercap/intel-rapl:0")
try:
    name = (zone / "name").read_text().strip()
    span = int((zone / "max_energy_range_uj").read_text())
    t0 = time.monotonic()
    e0 = int((zone / "energy_uj").read_text())
    time.sleep(0.5)
    e1 = int((zone / "energy_uj").read_text())
    t1 = time.monotonic()
    if span <= 0 or not (0 <= e0 < span and 0 <= e1 < span):
        raise ValueError("invalid counter range")
    delta = (e1 - e0) % span
    print(name, "mean_domain_watts", delta / 1e6 / (t1 - t0))
except (OSError, ValueError) as exc:
    print("HOLD: energy reading unavailable", exc)
```

이 코드는 counter reset이나 multiple wrap을 검출하지 못한다. 실제 lab에서는 driver uptime, sample interval의 안전한 wrap bound, timestamp uncertainty 및 external power measurement를 추가한다. 이번 작업에서 Intel system에서 실행하지 않았다.

## 7. Clock/voltage transition의 functional verification

일반 SoC에서 서로 다른 clock domain 간 CDC, power domain 간 isolation, retention 및 reset ordering이 필요하다. DVFS 중 clock frequency가 변할 경우 fixed timing assumption이 깨질 수 있다. 실제 CPU 내부 검증은 회사가 제공하는 authorized characterization flow가 필요하다. 공개 시스템에서는 workload reference, supported telemetry, reboot/resume, sustained load를 관측할 수 있다.

| ID | 시험 | 판정 근거 |
|---|---|---|
| P01 | CPU/firmware capability inventory | exact SKU, supported feature |
| P02 | supported active policy | observed config |
| P03 | steady compute | reference, frequency and energy |
| P04 | memory-bound workload | BW, CPU time, energy |
| P05 | burst | response latency and frequency |
| P06 | mixed core/accelerator | reference and shared budget |
| P07 | idle residency | core/package scope |
| P08 | wake latency | distribution and deadline |
| P09 | resume | restored device and data |
| P10 | temperature | steady vs transient |
| P11 | RAPL range | correct unit, scope and wrap |
| P12 | wall-meter cross-check | domain difference and uncertainty |
| P13 | long-run | repeated results and error logs |
| P14 | policy regression | versioned comparison |
| P15 | release evidence | exact settings and raw artifacts |

PROPOSED. Power and performance control의 목표는 최대 clock을 계속 유지하는 것이 아니라 correctness 및 service constraints를 충족하는 최적 energy/time-to-solution이다.

## 출처
- [P1 Linux intel_pstate](https://docs.kernel.org/admin-guide/pm/intel_pstate.html)
- [P2 Linux intel_idle](https://docs.kernel.org/admin-guide/pm/intel_idle.html)
- [P3 Linux power capping framework](https://docs.kernel.org/power/powercap/powercap.html)
- [Intel architecture manuals](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html)

확인일 2026-12-28. 최신 Linux documentation이 모든 배포판 kernel version과 동일하다고 가정하지 않는다. 실제 장비 power setting 변경 및 hardware 측정은 하지 않았다.
