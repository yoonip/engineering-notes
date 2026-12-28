# 32. CPU 타이머·PMU·성능 증거 — 측정과 추정을 구분하기

[목차](README.md) · [C source](host_pmu_lab.c) · [실제 로그](host_pmu_result.txt)

## 1. 시간과 cycle, instruction 수는 다르다

![Timer vs PMU](figures/60-pmu-timer-status.svg)

| 계측량 | 정의 | 예 |
|---|---|---|
| Wall-clock elapsed time | 실제 경과 시간 | CLOCK_MONOTONIC |
| CPU time | 해당 thread/process CPU 사용 시간 | OS CPU clock |
| Core cycles | 정의된 core cycle event | PMU |
| Retired instructions | 정의된 architectural retirement event | PMU |
| Cache miss / branch miss | 구현 및 event별 정의 | PMU counters |
| Reference counter | 특정 timebase에서 증가 | Arm generic timer, platform timer |

Cycle과 instruction count가 같은 측정 범위일 때 CPI=cycles/instructions, IPC=instructions/cycles를 계산한다. 100M retired instructions, 150M cycles라면 CPI=1.5, IPC≈0.667. 2 GHz가 실제 고정 frequency라고 가정하면 75 ms에 해당하지만 DVFS, virtualization, scheduling과 clock domain이 다르면 이 단순 계산이 맞지 않을 수 있다.

## 2. Arm, RISC-V, x86 timer 및 counter

| Architecture | 대표 관련 상태 | 확인할 조건 |
|---|---|---|
| AArch64 | CNTVCT_EL0 / CNTFRQ_EL0 | access permission, virtual counter offset, frequency |
| A-profile PMU | PMU event selection / count | implementation, OS exposure, filters |
| RISC-V | cycle/time/instret 관련 counter | ISA extensions, implemented counters, privilege access |
| x86-64 | TSC / PMU | timebase, serialization, OS permissions |
| Cortex-M7 | DWT CYCCNT (구현 및 enable 조건) | debug/trace availability, counter wrap |

Counter name이 cycle이라고 해서 모두 core active cycles를 동일하게 나타내는 것은 아니다. ARM generic timer와 core PMU cycle counter는 별개이다. 32-bit counter를 사용하는 환경의 wraparound 처리 및 overflow/interrupt는 사양에 맞게 설계한다. 이 장은 privileged register를 직접 설정하거나 counter 접근 제한을 변경하는 절차를 제공하지 않는다.

## 3. Linux perf_event_open 실습

현재 process/thread의 generic hardware instruction counter를 요청한다. exclude_kernel=1, exclude_hv=1. OS가 event를 제공하고 권한이 있는 경우 count와 time_enabled/time_running을 읽는다.

| 값 | 의미 |
|---|---|
| value | 실제 counter reading |
| time_enabled | event enabled duration |
| time_running | 실제 PMU에 할당되어 running한 duration |
| scaled estimate | running>0에서 value×enabled/running (multiplex estimate) |

Scaling은 estimate이며 정확한 hardware count가 아니다. 실제 측정 구간이 loop만 포함하도록 설계하고 start/stop/읽기 overhead를 평가한다. CPU event mapping과 filtering은 target의 PMU manual 및 kernel 계약을 확인한다.

## 4. 실제 결과: PMU blocked, timer measured

~~~text
PMU BLOCKED: errno=2 (No such file or directory)
timer workload: iterations=1000000 elapsed_ns=1170865 signature=9d2b506c9ed423a0
~~~

이번 host에서는 perf_event_open이 errno=2를 반환했다. 이 환경의 hardware event 요청을 사용할 수 없다는 사실만 확인했고, 정확한 원인이 kernel configuration인지 virtual PMU availability인지 별도 확인하지 않았다. 접근 제한을 바꾸거나 우회하지 않았다.

Timer는 1,000,000회 loop의 elapsed 1,170,865 ns를 반환하였다. 이는 1회 관측이며 performance benchmark로 비교할 수 있는 반복 통계는 아니다. Signature는 uint64_t 연산의 결과이다. 실제 instruction count나 cycles는 관측하지 않았으므로 CPI, IPC, GHz를 계산해 실측값처럼 표시하지 않는다.

## 5. 재현

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined host_pmu_lab.c -o host_pmu_lab
./host_pmu_lab
~~~

사용 가능한 PMU 환경에서는 count가 기록되며, 그렇지 않으면 BLOCKED와 timer 결과가 기록된다. 프로그램 exit 0은 timer 실행 완료를 의미하며 PMU 측정 성공을 의미하지 않는다. 이번 별도 재현 runner도 PMU=BLOCKED로 기록했다.

## 6. 실무 측정 계획

| 목표 | 최소 evidence | 주의 |
|---|---|---|
| instruction count | exact binary + PMU count | compiler optimization |
| cycles | CPU counter definition + same interval | DVFS / counter semantics |
| latency | dependency chain + repeated measurements | scheduling/overhead |
| throughput | independent work + repeated measurements | issue/port/memory bottleneck |
| cache misses | event definition + working-set trace | event may count different classes |
| power | approved physical measurement + workload/time sync | timer alone cannot provide power |

참고: [perf_event_open(2)](https://man7.org/linux/man-pages/man2/perf_event_open.2.html) · [Linux perf security](https://docs.kernel.org/admin-guide/perf-security.html) · [Arm Architecture reference](https://developer.arm.com/documentation/ddi0487/latest).
