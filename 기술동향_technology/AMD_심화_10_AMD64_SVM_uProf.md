# AMD 기술 심화 10 — AMD64 시스템 프로그래밍, SVM/NPT, uProf 6.0과 CPU 성능 검증
> 조사 기준 2026-12-28. 독립 기술 리더 관점의 공개 자료 및 일반 architecture/OS 설명. 실제 AMD 내부 microarchitecture, privileged hardware implementation 및 신규 장비 시험 결과를 주장하지 않는다. 정상적인 own-application profiling, educational address translation arithmetic 및 CPU correctness에 한정한다.
> [심화 1: Zen/Chiplet](AMD_심화_01_CPU_Chiplet_GPU_NPU.md) · [심화 5: Firmware/Memory](AMD_심화_05_DRAM_Firmware_Platform.md) · [심화 9: ZenDNN](AMD_심화_09_Numerics_ZenDNN_MXFP.md)

## 1. ISA와 CPU implementation을 구분하는 시스템 엔지니어
AMD64는 x86을 64-bit 환경으로 확장한 ISA이다. ISA는 architecturally visible registers, instruction semantics, exceptions, memory ordering 및 execution mode를 정의한다. Zen은 이 ISA를 구현하는 AMD CPU microarchitecture이다. 같은 ISA라도 instruction latency, pipeline, cache, TLB, performance counter, frequency 및 execution resource가 다를 수 있다. 따라서 ISA conformance와 performance characterization은 분리한다.

| 계층 | 예 | 검증의 관점 |
|---|---|---|
| ISA | integer, SIMD, atomic, control flow | architectural result |
| ABI | argument register, stack alignment, return | compiler/linking interoperability |
| OS | process, thread, virtual memory, interrupt | system behavior |
| microarchitecture | decode, execution, caches, predictor | performance, timing, power |
| platform | firmware, memory, I/O, sockets | boot, topology, integration |

### 1.1 x86-64와 Arm64의 차이를 알아야 하는 이유
x86-64는 variable-length instruction을 사용하고 AArch64는 주된 instruction encoding이 32-bit fixed length이다. 둘 모두 load/store, register, vector operation 및 exception 처리 계약이 있으나 encoding, addressing, memory ordering, calling convention, privileged modes는 다르다. x86 binary가 ARM CPU에서 native로 실행되는 것이 아니다. C 프로그램의 portability와 ISA binary compatibility도 다른 문제다.

| 개념 | AMD64/x86-64 | AArch64 |
|---|---|---|
| integer registers | 16 GPR in 64-bit mode | X0~X30 및 SP |
| program flow | RIP, flags | PC, NZCV 및 branch |
| privilege | CPL/rings | Exception Levels |
| SIMD | SSE/AVX 계열 (지원 확인) | Advanced SIMD/NEON 및 지원 확장 |
| virtual memory | x86 paging | translation tables |
| ABI | SysV AMD64/Windows x64 등 | AAPCS64/platform ABI |

예시 C의 signed overflow는 undefined behavior일 수 있지만 assembly add는 정해진 bit-width semantics를 따른다. Compiler가 언어의 계약에 따라 최적화하기 때문이다. ISA-level golden과 source-language-level golden을 구분한다.

## 2. 명령어 기능 검출과 SIMD dispatch

CPUID는 CPU의 architectural capability 및 식별 정보를 질의하는 수단이다. 실제 OS의 지원과 enabled execution state, compiler target 및 library dispatch가 함께 맞아야 AVX 계열을 사용할 수 있다. 제품 이름만으로 지원 instruction을 가정하지 않는다. 해당 ISA feature를 지원하지 않는 CPU에서 target-specific binary를 무조건 실행하면 실패할 수 있다.

~~~mermaid
flowchart TD
 A["Portable application"] --> F["CPU and OS capability check"]
 F --> D{"Supported optimized path?"}
 D -->|Yes| S["Select compatible SIMD implementation"]
 D -->|No| P["Portable fallback"]
 S --> G["Same functional result / tolerance"]
 P --> G
 G --> M["Measure latency, throughput, energy"]
~~~

대표 연산:
- Scalar integer: 주소와 index, control processing, bitwise arithmetic.
- SIMD integer: packed data processing, integer dot product 및 일부 quantized inference.
- SIMD floating point: FP32/FP64/지원되는 FP16 등의 vector arithmetic.
- Atomic: thread 간 shared state의 synchronization을 구성하는 연산.
- Hardware virtualization: hypervisor가 guest CPU context를 실행하는 플랫폼 기능.

AVX-512의 512-bit vector는 FP32 16개 또는 FP64 8개의 lane을 담을 수 있다. 각 lane을 독립적으로 연산한다고 해서 실제 코어가 모든 vector instructions를 매 cycle 동일 throughput으로 실행한다는 뜻은 아니다. 512-bit FP32 FMA 1 instruction의 산술 count는 16×2=32 FLOP이라는 convention을 사용할 수 있지만 instruction issue rate, mask, dependencies, memory supply가 별도다.

### 2.1 ABI: 함수 호출도 시스템의 계약이다
SysV AMD64 ABI와 Windows x64 ABI는 일반적인 argument register 및 stack 사용 규칙이 다르다. compiler, assembler, library 및 OS의 ABI를 섞으면 잘못된 결과가 생긴다. 함수의 C source가 같아도 compiled code와 debug symbol, unwind metadata, alignment는 platform-specific이다. C/C++에서 ABI-compatible object files와 library version을 고정한다.
Validation: C reference와 optimized implementation의 output 대조, boundary element counts, legal alignment, tail handling, signed/unsigned types, floating tolerance. CPU 기능 미지원 시 fallback이 정상적으로 선택되는지도 확인한다.

## 3. Memory model과 C11 atomic synchronization
Cache coherence가 같은 cache line의 일관성을 제공한다고 해서 모든 주소에 대한 load/store가 source-code 순서대로 다른 코어에 보인다는 뜻은 아니다. x86 memory ordering은 Arm과 다르며, C/C++ compiler의 언어 메모리 모델도 별개다. volatile은 thread-safe atomic이나 synchronization primitive를 대신하지 않는다.

~~~mermaid
sequenceDiagram
 participant P as Producer thread
 participant F as Atomic ready flag
 participant C as Consumer thread
 P->>P: Initialize ordinary payload
 P->>F: Release-store ready
 C->>F: Acquire-load ready
 F-->>C: Observed published state
 C->>C: Read payload and verify
~~~

위 예시는 one-time publication이며 acquire load가 release store의 값을 읽는 경우의 synchronization 관계를 설명한다. 다중 producer, 반복 reuse, lifetime이 있는 queue에는 추가 ownership protocol이 필요하다. 단순 fence나 volatile로 DMA device ordering을 해결하려 하지 않는다. DMA는 Linux/driver API 및 hardware contract에 따른다.

교육용 C11 모델 [amd_atomic_publication.c](amd_atomic_publication.c)는 두 pthread와 C11 atomics를 사용하여 한 번의 payload publication을 수행한다. CPU golden 값 및 종료 상태를 확인한다. 실제 AMD CPU에서 동작했는지는 별도 검증 기록의 host architecture를 따른다. microarchitecture benchmark나 AMD silicon characterization이 아니다.

## 4. Virtual memory, interrupt, exception의 역할

가상 주소를 physical address와 분리하면 process memory 관리, 보호 및 공유가 가능하다. TLB는 address translation의 cache이며 page walk의 비용은 cache hierarchy, page size, concurrent accesses에 따라 달라진다.
- Page fault: 해당 접근의 translation/permission/상태를 OS가 처리하는 architectural exception. 모든 page fault가 오류 종료를 뜻하지는 않는다.
- Interrupt: timer/device 등의 asynchronous event를 처리.
- System call: user application이 정의된 OS interface로 kernel service를 요청.
- Context switch: OS가 실행 thread를 바꾸고 필요한 architectural state를 관리.

실제 동작은 architecture manual과 OS를 따른다. 임의 privileged register modification 또는 isolation bypass는 다루지 않는다.

가상의 4-level page translation과 4 KiB page: 4×9-bit index +12-bit offset =48-bit virtual-address representation. 각 level이 512 entries일 때의 산술이다. 실제 지원 VA width, canonical address 규칙, 5-level paging 여부, huge page 및 page table entry encoding은 CPU와 OS feature support에 따라 다르다.
Page size가 커지면 TLB reach가 증가할 수 있지만 fragmentation 및 allocation behavior가 달라진다. 128 entries를 가정하면 4 KiB는512 KiB, 2 MiB는256 MiB reach. CPU의 실제 TLB entry 수가 아니다.

## 5. AMD SVM과 Nested Page Tables
AMD-V/SVM은 hardware-assisted virtualization의 AMD architecture 계열이다. Linux KVM x86 MMU documentation [1]은 AMD의 NPT와 Intel EPT를 two-dimensional paging(TDP)로 분류한다. 일반 virtualization에서 guest OS는 자신의 virtual memory를 관리하고 hypervisor는 할당된 guest physical memory를 host physical memory로 연결한다.

~~~mermaid
flowchart TD
 A["Guest application: GVA"] --> B["Guest page translation"]
 B --> C["Guest physical address: GPA"]
 C --> D["Nested page translation: NPT"]
 D --> E["Assigned host physical memory: HPA"]
 H["Hypervisor / KVM"] -. "Owns VM resource mapping" .-> D
 O["Host OS memory management"] -.-> E
~~~

Guest virtual address(GVA), guest physical address(GPA), host physical address(HPA), host userspace virtual address(HVA)는 다른 coordinate system이다. 동일한 숫자가 동일한 memory를 의미하지 않는다. KVM은 guest의 standard MMU behavior와 host memory mapping, protection 및 correctness를 함께 제공해야 한다.[1]

### 5.1 Nested translation의 비용
가상의 4-level guest page walk와 4-level nested page walk에서 cache/TLB 및 special optimizations가 전혀 없다고 가정한다. guest page table entry를 읽기 위해 NPT translation이 필요하고 최종 guest data address도 NPT translation이 필요하다. 단순 모델에서 guest level 4개 × (nested level 4 + guest entry read 1) + final nested level 4 =24 translation-related memory accesses, 마지막 data read까지 포함하면25. 실제 CPU의 page-walk caches, large pages, overlapping operations, TLB와 access pattern이 비용을 크게 줄일 수 있다. 이 값은 실제 Zen의 latency나 측정된 접근 횟수가 아니다.

| 상황 | 비용을 결정하는 주요 요인 |
|---|---|
| TLB hit | cached translation, access permissions |
| page walk | guest/nested hierarchy, cache locality |
| virtualized I/O | device model, driver, queue, scheduling |
| VM exit/entry | event type, hypervisor handling |
| large guest memory | allocation/NUMA locality, TLB reach |
| concurrent VMs | CPU scheduling and memory contention |

### 5.2 Hypervisor의 정상 검증
가상화 지원 여부, VM configuration, guest CPU feature exposure, VM memory limits, guest boot, virtual I/O, normal shutdown 및 restart를 확인한다. guest/host의 clock source와 CPU topology, allocation policy를 기록한다. 허가된 격리 환경에서 guest application의 계산과 memory usage를 확인하며 다른 VM 또는 host의 보호 자원을 탐색하지 않는다.

| ID | normal scenario | evidence |
|---|---|---|
| VM-01 | guest boot/normal shutdown | console, status, manifest |
| VM-02 | exposed CPU capabilities | guest inventory vs configured policy |
| VM-03 | memory-bound application | golden output, memory placement |
| VM-04 | supported virtual I/O | own data checksum, completion |
| VM-05 | concurrent own VMs | workload goodput, fairness |
| VM-06 | supported migration/restart | application integrity, clock behavior |

실제 SVM/NPT/KVM 환경의 신규 VM을 실행하지 않았다. SEV와 confidential computing은 별도 [심화 3](AMD_심화_03_DPU_RAS_Confidential_Computing.md)을 참고한다.

## 6. Timekeeping: TSC와 wall clock, cycle counter를 혼동하지 않는다
Linux KVM x86 timekeeping 문서 [2]는 TSC synchronization 및 virtualization을 다룬다. 현대 시스템에서 invariant TSC가 지원되는 경우 TSC frequency와 현재 CPU core clock은 다를 수 있다. 따라서 TSC delta를 무조건 core cycles로 해석하면 안 된다. VM에서의 virtual time, guest monotonic clock, host wall time, CPU time을 구분한다.
성능 시험에서 monotonic elapsed time을 사용하고, 동일 host/guest의 clock source, virtualization state, scheduling noise와 warmup을 기록한다. CPU migration 및 clock handling의 제품별 실제 동작은 platform support에 따른다.

예시 elapsed=0.01 s 동안 reference counter가 25M ticks 증가하면 reference rate 2.5 GHz라는 산술이지만 실제 core boost frequency를 의미하지 않는다. PMU cycles 및 effective clock 측정은 별도 도구/정의가 필요하다.

## 7. AMD uProf 6.0: CPU bottleneck을 찾는 방법론
AMD의 2026-11-05 release notes [3]는 uProf 6.0에서 Venice, Sorano, ShimadaPeak 지원, Zen4+ pipeline utilization analysis, Zen6 remote socket memory access 관련 IBS 개선, simultaneous IBS/PMC collection 등 기능을 소개한다. 제품과 OS별 지원 configuration이 다르다.
uProf CPU profiler는 time/event/IBS sampling을 지원하며 [4][5][6]은 statistical profiling 및 IBS Fetch/Op의 차이를 설명한다.

| profiling 방법 | 관측 | 한계 |
|---|---|---|
| Timer sampling | hotspot / time attribution | 짧은 작업의 sample 부족 |
| PMC counting | cycles, retired instructions 등 집계 | event definition, multiplexing |
| Event-based sampling | 이벤트 발생 기반 위치 추정 | skid, attribution |
| IBS Fetch | sampled instruction fetch 관련 정보 | sampling, frontend 범위 |
| IBS Op | sampled micro-op execution 관련 정보 | sampling, supported metrics |
| OS tracing | scheduling, page faults, I/O timeline | instrumentation overhead |
| GPU tracing | HIP/HSA 및 GPU activity | target/runtime support |

PMC event와 source line 연결에 skid가 발생할 수 있고 IBS는 instruction-related attribution을 개선하는 접근이다. uProf 6.0 문서에서 Zen6의 IBS Fetch/Op predefined profile 구분을 확인한다. 통계 sampling을 전체 instruction trace와 혼동하지 않는다.

~~~mermaid
flowchart TD
 A["Golden workload + version manifest"] --> B["Unprofiled baseline"]
 B --> C["Find hotspot / timeline"]
 C --> D{"Primary hypothesis"}
 D --> E["Frontend: fetch / branch"]
 D --> F["Backend: execution / memory"]
 D --> G["OS: scheduling / I/O"]
 E --> I["Supported PMC / IBS / trace"]
 F --> I
 G --> I
 I --> H["One justified code or policy change"]
 H --> R["Independent A/B + holdout + correctness"]
 R --> B
~~~

### 7.1 Metric을 실제 계산으로 연결하기
가정 retired instructions 2.4e9, counted cycles 1.2e9, branch instructions 4e8, branch misses 2e7.
- IPC=2.0, CPI=.5.
- branch miss rate=5%.
- MPKI (branch misses per kilo-instructions)=8.333.
- 64-byte cache line, 1e7 실제 last-level misses가 모두 full-line memory fetch를 발생한다고 가정할 때 traffic 640 MB. 실제 writeback, prefetch, coherence, hit in another cache, compression 등으로 달라진다.

IPC는 workload의 효율을 비교하는 유용한 지표이나 서로 다른 instruction count나 ISA width가 있는 workload의 useful work를 직접 나타내지 않는다. vectorization으로 instruction 수가 감소하면 IPC가 낮아도 전체 시간이 짧아질 수 있다.

### 7.2 정상 own-process Linux 관측 예시
~~~bash
lscpu
command -v perf
# 지원되는 경우 자신의 컴파일된 교육용 프로그램만 실행해 집계
# perf stat -e cycles,instructions,branches,branch-misses -- ./amd_atomic_publication
~~~
이 예시는 normal profiling의 의미를 설명한다. 실제 perf 권한, PMU support 및 counters available 여부에 따라 N/A가 될 수 있으며, 본 문서 작성 시 perf/uProf hardware counter는 실행하지 않았다. 시스템의 권한을 완화하거나 다른 사용자의 process를 profiling하지 않는다. uProf의 정확한 실행 방식은 설치한 6.0 문서 및 지원 profile을 확인한다.

## 8. CPU 최적화 및 측정 계획
| symptom | potential cause | discriminating observation |
|---|---|---|
| 낮은 IPC | cache/TLB miss, branch, dependency | event + IBS + source |
| 높은 branch miss | input distribution, code shape | actual executed branch and compiler |
| remote memory latency | NUMA allocation/affinity | topology and supported IBS |
| high CPU utilization but low goodput | lock/contention, spin | thread timeline and useful outputs |
| high memory BW, slow compute | memory-bound or poor reuse | throughput vs arithmetic intensity |
| inconsistent p99 | scheduling, thermal, I/O | synchronized environment/time series |

실무 release gate: same input/quality, exact compiler flags and binary hash, matched hardware/power policy, warmup, repeated measurements, statistical uncertainty, holdout, regression. Counter collection overhead와 multiplexing을 기록한다. 계측 결과가 가설에 반하는 경우 가설을 수정하고 단순한 CPU 점수 경쟁으로 돌아가지 않는다.

## 9. 실습과 참조
[공통 Python 모델](amd_platform_models.py): nested page walk의 교육 산술, IPC/MPKI, queue와 memory models. [C11 publication](amd_atomic_publication.c): one-time release/acquire correctness. 실제 SVM 및 AMD silicon instruction sampling과는 구분된다.

## 원문
1. [Linux KVM x86 MMU theory](https://docs.kernel.org/virt/kvm/x86/mmu.html)
2. [Linux KVM timekeeping](https://docs.kernel.org/virt/kvm/x86/timekeeping.html)
3. [AMD uProf 6.0 release notes 2026-11-05](https://docs.amd.com/r/en-US/63856-uProf-release-notes/1.-Release-Highlights)
4. [AMD uProf performance analysis](https://www.amd.com/en/developer/uprof/uprof-performance-analysis.html)
5. [uProf 6.0 Introduction to IBS](https://docs.amd.com/r/en-US/68658-uProf-getting-started-guide/Introduction-to-IBS-Instruction-Based-Sampling?contentId=gx8fiGM7ZCvgGUC~eaZpBg)
6. [uProf 6.0 hardware counters](https://docs.amd.com/r/en-US/68658-uProf-getting-started-guide/Hardware-Counters)
7. [uProf predefined sampling configuration](https://docs.amd.com/r/en-US/57368-uProf-user-guide/6.3.-Predefined-Sampling-Configuration?contentId=ppG4xCexc8SVmYxj6lcOig)
8. [AMD64 Architecture Programmer's Manual Volumes 1–5, further reading](https://docs.amd.com/api/khub/documents/68GKiN0gMEd6bMddsmhPwg/content) (공개 ISA reference로 안내; 이 글은 PDF 전체를 검토한 결과가 아니다.)

**결론:** CPU 검증은 ISA가 정의하는 observable behavior, OS/ABI와 가상화의 계약, 실제 workload의 correctness 및 performance evidence를 나누어 접근해야 한다. uProf의 PMC/IBS는 원인 가설을 구분하는 도구이며 그 자체로 기능 또는 신뢰성 PASS를 의미하지 않는다.
