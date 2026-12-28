# AMD 기술 심화 15 — MI300 3.5D Packaging, PDN, 열 결합, EDA와 GPU Partitioning
> 공개 자료 기준 2026-12-28. 독립 engineering review. AMD 내부 package drawing, confidential design rules, yield/field failure rate 및 신규 실물 시험은 주장하지 않는다. 2024년 연구 및 발표는 2026년 새 제품 발표로 취급하지 않는다.
> 선행: [칩렛과 3D V-Cache](AMD_심화_01_CPU_Chiplet_GPU_NPU.md), [제조/신뢰성](AMD_심화_06_DFT_Manufacturing_Validation.md), [UCIe](AMD_심화_07_PCIe6_CXL_UCIe.md).

## 1. 3.5D packaging이라는 표현이 의미하는 것
AMD의 2024 IEEE ECTC 논문 공개 초록 [1]은 MI300X 750 W accelerator package에 direct Cu-Cu hybrid bonding, 2.5D silicon interposer, metal thermal interface material(TIM)을 결합한 이종 집적 구조를 설명한다. AMD/Synopsys의 공식 협업 글 [2]은 MI300X에 8 accelerator chiplets 및 4 I/O chiplets, TSMC CoWoS interposer가 사용됨을 설명한다. 3.5D는 3D stacking과 2.5D interposer의 결합을 설명하는 명칭이지 물리적인 3.5차원 소자라는 뜻은 아니다.
MI300X는 2023-12-06 출시 CDNA3, TSMC 5nm/6nm, 304 CU, 1216 matrix cores, 192 GB HBM3, 5.3 TB/s급 peak memory bandwidth의 제품이다.[3] 이번 글은 세대 비교가 아니라 package-level integration의 의미를 분석한다.

~~~mermaid
flowchart TD
 X0["Compute XCDs (8 in MI300X)"] --- B["Vertical hybrid-bond connections"]
 B --- IO["I/O dies (4 in MI300X)"]
 IO --- S["Silicon interposer: lateral interconnect"]
 H["HBM stacks"] --- S
 S --- P["Package substrate"]
 P --- O["Board + power + I/O"]
 T["Thermal interface and cooling"] -.-> X0
 T -.-> H
~~~
이 도식은 hierarchy만 표시한다. 실제 die 위치, stack 수, microbump pitch 및 signal route를 재현한 물리 도면이 아니다.

| 기술 | 역할 | integration challenge |
|---|---|---|
| Silicon interposer | 짧고 조밀한 lateral links | area, routing, power distribution |
| Hybrid bonding | direct vertical die connection | alignment, planarity, contamination, inspection |
| TSV | silicon thickness 방향 electrical path | stress, capacitance, keep-out, resistance |
| Microbump | stack/interposer 간 electrical/mechanical joint | pitch, fatigue, underfill |
| RDL | pad redistribution | routing density and parasitics |
| TIM | die/cooling 사이 thermal interface | contact quality, aging, flatness |
| Package substrate | board-level signal/power distribution | warpage, routing and current capacity |

기술의 명칭만으로 interface pitch, capacity, yield 또는 제품 수명을 추정하지 않는다.

## 2. Power Delivery Network (PDN): 높은 전류와 작은 impedance
PDN은 board VRM, planes, package substrate, die-level interconnect 및 decoupling을 포함하는 electrical system이다. voltage droop가 일어나면 logic timing margin, memory/PHY behavior에 영향이 갈 수 있다. 여러 die의 activity가 동시에 바뀌면 local 및 shared supply network의 interaction이 중요하다.
~~~mermaid
flowchart LR
 V["Board power / regulation"] --> B["Board PDN"]
 B --> P["Package power paths"]
 P --> I["On-die distribution"]
 I --> L["Dynamic compute load"]
 D1["Board decoupling"] --- B
 D2["Package decoupling"] --- P
 D3["On-die capacitance"] --- I
~~~
### 2.1 Target impedance 교육 모델
허용 transient voltage deviation ΔV와 current step ΔI를 가정하면 Z_target=ΔV/ΔI. 예시 ΔV=20 mV, ΔI=100 A →0.2 mΩ. 이는 제품 실제 rail, permitted deviation 또는 operating point가 아니다. impedance가 frequency-dependent이고 load step은 time-dependent이므로 단일 target number로 전체 PDN을 sign off하지 않는다.
가상 L=100 pH, current slope 1 A/ns에서 V=L·dI/dt=0.1 V. 작은 inductance도 빠른 transient에 영향을 줄 수 있다. 실제 공급망에서는 여러 distributed paths, decoupling 및 regulator dynamics가 함께 작동하므로 단순 lumped model의 결과를 실물 rail droop로 보고하지 않는다.

### 2.2 Decoupling의 ESR/ESL
단순 series RLC capacitor impedance Z=ESR+jωESL+1/(jωC). resonance f0=1/(2πsqrt(LC)). 가상 100 nF, 0.5 nH이면 약22.51 MHz. 실제 PCB/package에는 mounting inductance, multiple capacitors, power planes, resonances/antiresonances 및 damping이 존재한다. 많은 capacitor를 무조건 추가하면 모든 frequency에서 impedance가 줄어든다는 법칙은 없다.
계측 및 검증: calibrated impedance measurement 또는 extracted/simulated PDN response, approved load step의 rail sensor/scope waveform, synchronized workload correctness. 임의 power rail modification이나 규격 밖의 stress는 하지 않는다.

### 2.3 Current density / electromigration
Current density J=I/A. 작은 단면에 큰 전류가 집중되면 reliability 평가가 필요하다. Black equation 계열은 전류밀도와 온도에 따른 electromigration lifetime의 경험적 관계를 나타낸다. material, geometry, temperature 및 failure mechanism에 맞는 parameter가 없으면 lifetime 숫자를 예측할 수 없다. AMD의 실제 배선별 current density, foundry EM rule 또는 internal guardband는 공개 자료 없이 단정하지 않는다.

## 3. Thermal design: chiplet끼리 서로를 가열한다
~~~mermaid
flowchart TD
 X["Compute die hotspot"] --> T["Vertical thermal path"]
 H["HBM stack"] --> C["Shared package thermal path"]
 X -. "Lateral thermal coupling" .-> H
 T --> M["TIM / spreader / cold plate"]
 C --> M
 M --> O["Cooling medium / ambient"]
~~~
기본 steady-state ΔT=P×Rθ는 단일 thermal path approximation이다. multi-die package에는 서로 다른 die power 및 thermal coupling이 존재한다. 선형화한 2-node model ΔT1=R11·P1+R12·P2, ΔT2=R21·P1+R22·P2.
가상 R11=.2 K/W,R22=.3 K/W,R12=R21=.05 K/W, P1=100 W,P2=40 W →ΔT1=22 K,ΔT2=17 K. 두 die가 완전히 독립적이면 각각 20 K,12 K. 실제 thermal path는 temperature-dependent materials, spatial distribution, flow, interface resistance 및 transient가 필요하다.
### 3.1 Thermal transient
가상의 first-order thermal RC: ΔT(t)=P·Rθ·(1−exp(−t/(RθCθ))). τ=RθCθ. Rθ=.2 K/W,Cθ=10 J/K →τ=2 s, 1τ에서 최종 ΔT의 약63.2%. 이는 measured MI300 thermal impedance가 아니다. 짧은 burst workload와 sustained workload는 다른 thermal margin을 볼 수 있다.
### 3.2 Cooling energy
가상의 liquid loop 열 제거율 Q=mass_flow×specific_heat×ΔT. water-like coolant .1 kg/s, cp=4180 J/(kg·K), ΔT=5 K이면 2090 W. 실제 coolant composition, flow, pressure, leak prevention, facility design은 qualified engineering 기준에 따른다. accelerator power가 모두 특정 냉각수 경로로 전달된다고 가정하지 않는다. 이는 장비 냉각 설정 권고가 아닌 heat balance arithmetic이다.

## 4. Mechanical reliability와 process variation
Coefficient of thermal expansion(CTE) 차이는 온도 변화 시 서로 다른 재료 사이 strain/stress를 만들 수 있다. 단순 free thermal expansion mismatch ΔL=L·Δα·ΔT. 가상 L=30 mm, Δα=10 ppm/K, ΔT=50 K이면 15 µm. 실제 assembly에는 constraint, elastic/plastic behavior, creep, underfill 및 geometry가 있으므로 이를 실제 package warpage로 보고하지 않는다.
| mechanism | engineering question | evidence |
|---|---|---|
| bond void/open | 제조 결함 및 interface continuity | qualified inspection/electrical test |
| thermal cycling | joint fatigue/CTE interaction | approved package qualification |
| warpage | flatness/attach/cooling contact | calibrated metrology |
| moisture | package material/interface degradation | qualified reliability records |
| TIM aging | thermal resistance increase | pre/post thermal characterization |
| die variation | pairing/binning and worst combinations | lot trace and sample distribution |

IEEE ECTC [1]의 공개 초록은 package-level reliability results가 논문에 제시된다는 사실을 확인할 수 있다. 본 리뷰는 공개 초록을 읽은 것이며 논문의 상세 시험 조건, sample 수 및 PASS 표 전체를 검증한 것이 아니다. 논문 DOI를 원문으로 안내한다.

## 5. Die-to-die timing 및 EDA co-design
AMD/Synopsys 협업 [2]은 multi-die design에서 power distribution, thermal, signal integrity와 3DIC 설계 도구의 역할을 설명한다. EDA tool 하나로 모든 물리 문제를 해결한다는 뜻은 아니다.
~~~mermaid
flowchart TD
 A["System architecture / die partition"] --> F["Package floorplan + interface contracts"]
 F --> E["Electrical extraction: SI / PI"]
 F --> T["Thermal + mechanical modeling"]
 F --> D["Die-level timing / logic verification"]
 E --> C["Cross-die timing / margin"]
 T --> C
 D --> C
 C --> P["Prototype characterization"]
 P --> Q["Qualification and correlation"]
 Q --> F
~~~
| 분석 | 입력 | output |
|---|---|---|
| STA | clock/constraint, characterized cells, parasitics | setup/hold margins |
| SI | extraction, channel, Tx/Rx models | attenuation, reflections, waveform |
| PI | current, PDN impedance, regulator/decap | droop/IR/EM evidence |
| Thermal | die power map, material, boundary condition | hotspot/transient/coupling |
| Mechanical | package geometry/material | warpage/stress/reliability risk |
| Test | interface fault model, coverage and observability | screening/diagnostic evidence |

Pre-silicon model과 post-silicon measurement correlation이 중요하다. mismatch는 모델의 boundary conditions, sensor calibration, workload, manufacturing variance 또는 실제 defect 중 무엇인지 구분한다. package-level test는 die-level test를 대체하지 않으며 known-good dies도 assembly 이후 상호작용 문제를 일으킬 수 있다.

## 6. AMD Instinct GPU partitioning: 물리 칩렛을 논리 자원으로 활용
AMD SMI 27.2.0 공개 documentation [4]은 select CDNA3 이후 Instinct GPU의 partitioning을 compute grouping과 HBM memory division이라는 독립적인 두 차원으로 설명한다. 지원 모드는 ASIC/firmware에 따라 다르며 RDNA에서 해당 API가 지원되지 않을 수 있다. 실제 배포된 SMI 버전 및 compatibility matrix를 확인한다.
MI300X의 XCD는 compute die, MI300A의 CCD는 CPU cores와 L3를 포함하는 die라는 제품 구조가 partitioning 설계에 연결된다. compute partition과 memory partition이 동일한 수의 logical devices를 만든다고 가정하지 않는다.

~~~mermaid
flowchart TD
 G["Physical multi-die Instinct accelerator"] --> C["Supported compute partition grouping"]
 G --> M["Supported memory partition policy"]
 C --> L["Logical accelerator resource"]
 M --> L
 L --> R["Runtime / scheduler / workload"]
 R --> T["Per-workload correctness, locality, fairness"]
~~~
가상의 192 GB physical memory를 4개 equal allocation으로 분할하면 nominal 48 GB/partition이다. 실제 usable memory는 reserved space, mode support 및 topology에 의존한다. 이는 AMD가 모든 MI300X에서 4개의 동일 logical GPU를 제공한다는 사양 주장이 아니다.
Partitioning의 목적은 workload consolidation, locality 및 resource management일 수 있다. performance isolation과 security isolation은 별도의 요구다. device/firmware의 supported trust boundary를 문서로 확인해야 한다. 이 리뷰는 정상 resource inventory 및 own workload 검증만 다룬다. privileged configuration, partition 변경 명령 또는 다른 tenant 접근을 제공하지 않는다.

| acceptance | evidence |
|---|---|
| supported configuration | GPU/SKU/FW/SMI version and official support |
| inventory | logical and physical identity |
| capacity | reserved and usable memory definitions |
| locality | same workload, placement, supported counters |
| fairness | per-workload goodput under concurrent normal use |
| lifecycle | approved recovery and resource cleanup |
| correctness | independent per-workload golden reference |

## 7. Engineering decision — package/firmware/software 공동 검증
가장 위험한 오류는 각 subsystem의 단독 PASS가 전체 시스템 PASS로 오해되는 것이다. 예를 들어 sustained compute workload에서 temperature/clock 변화, memory latency tail 및 error counters가 함께 달라질 수 있다. 이는 thermal cause의 증명이 아니라 검증할 가설이다.
| symptom | hypotheses | evidence |
|---|---|---|
| load transition 이후 error | PDN transient, SW race, link margin | synchronized approved waveform/log |
| 특정 placement에서 bandwidth 저하 | locality, fabric, partition policy | actual topology and counters |
| 장시간 throttle | cooling capacity, hotspot, power policy | thermal/clock and workload time series |
| 특정 package/lot 편차 | process/assembly, board fixture | traceability and qualified characterization |
| sporadic incorrect output | software, memory, compute, fabric | exact input/golden and error record |

공통 모델은 target impedance, capacitor resonance, 2-node thermal coupling, first-order RC, CTE mismatch 및 가상 cooling heat balance를 계산한다. [amd_edge_models.py](amd_edge_models.py). 실제 package design file, measurement 및 qualification 결과는 포함하지 않는다.

## 참고 자료
1. [IEEE ECTC 2024, 3.5D Advanced Packaging Enabling Heterogenous Integration of HPC and AI Accelerators (공개 초록)](https://ieeexplore.ieee.org/abstract/document/10564877/) — DOI 10.1109/ECTC51529.2024.00391.
2. [AMD and Synopsys collaborate on the development of complex AI chips](https://www.amd.com/en/blogs/2024/amd-and-synopsys-collaborate-on-the-development-of.html)
3. [AMD Instinct MI300X product specifications](https://www.amd.com/en/products/accelerators/instinct/mi300/mi300x.html)
4. [AMD SMI 27.2.0 GPU partitioning](https://rocmdocs.amd.com/projects/amdsmi/en/latest/conceptual/partition.html)
5. [AMD Instinct customer acceptance guide](https://instinct.docs.amd.com/projects/system-acceptance/en/latest/)

**결론:** 3D packaging과 chiplet integration은 transistor 성능을 단순 합산하는 문제가 아니라 power delivery, SI, thermal/mechanical reliability, manufacturing test, software-visible resource topology를 함께 설계하는 문제다. 논문 초록 및 공식 자료에서 확인한 사실과 본문의 독립 공학 모델을 분리한다.
