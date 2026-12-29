# AMD 기술 심화 18 — Vivado 2026.2 물리 구현, STA, XDC, CDC와 Timing Closure
> 조사일 2026-12-29. AMD UG903 2026.2(2026-11-20) 및 UG906 2026.2(2026-11-25)를 기반으로 한 독립 engineering analysis. 실제 AX7015B/Nexys4 DDR에는 아직 이 보고서의 신규 설계를 구현하지 않았다. 예시 clock과 delay는 특정 board constraints가 아닌 교육용이다.
> [심화 2: FPGA/AXI](AMD_심화_02_AdaptiveSoC_PCIe.md) · [심화 6: 검증](AMD_심화_06_DFT_Manufacturing_Validation.md)

## 1. RTL simulation PASS와 실제 실리콘 PASS의 차이
FPGA에서 RTL은 논리 동작을 설명하고 synthesis는 이를 LUT/FF/DSP/BRAM 등 물리 resource에 mapping한다. Placement와 routing은 해당 resource의 위치 및 연결을 정한다. Static Timing Analysis(STA)는 설정된 clock, timing constraint와 process/voltage/temperature delay model에 따라 경로의 시간적 적합성을 분석한다. 실제 hardware에서 모든 신호가 이상적인 RTL simulator처럼 동시에 움직이는 것은 아니다.

~~~mermaid
flowchart TD
 R["Requirements + RTL + testbench"] --> S["Simulation / lint / CDC intent"]
 S --> N["Synthesis: logic mapping"]
 X["XDC: clocks, I/O timing, justified exceptions"] --> N
 N --> P["Placement"]
 P --> T["Routing"]
 T --> A["Post-route STA + DRC + methodology"]
 X --> A
 A --> B["Bitstream and exact artifact identity"]
 B --> H["Board-level functional and electrical validation"]
 H --> L["Regression / release gate"]
~~~

| 단계 | 산출물 | PASS의 의미 | 증명하지 않는 것 |
|---|---|---|---|
| RTL simulation | waveform, scoreboard | test vector에서 논리 동작 | 실제 routing delay |
| Synthesis | netlist, utilization | RTL mapping 성공 | post-route timing |
| Place/route | implemented checkpoint | resource 연결 완료 | 모든 path의 margin |
| STA | WNS/TNS/WHS/THS, constraints | 모델과 정의된 constraint 내 timing | unconstrained behavior, 모든 기능 |
| CDC/RDC review | crossing evidence | structural/control 검토 | metastability의 절대 부재 |
| Hardware | ILA, DMA output, sensor logs | 시험한 실물 조건 | 전체 PVT 및 모든 생산 sample |

Vivado 2026.2 UG906은 timing summary를 sign-off에 사용하되 상세 report와 constraints의 누락을 함께 검토하도록 안내한다.[1] 특히 Tcl에서 unconstrained path 보고가 기본으로 빠질 수 있으므로 해당 option을 확인한다.[2]

## 2. Setup/Hold: clock edge가 아니라 path의 도착 시간으로 사고한다
### 2.1 Register-to-register path
~~~mermaid
flowchart LR
 C["Clock source"] --> L["Launch FF"]
 C --> D["Capture FF"]
 L --> Q["Clock-to-Q"]
 Q --> F["Combinational logic + routing"]
 F --> D
~~~
정의: launch clock arrival L, capture clock arrival C, period T, max/min clock-to-Q 및 data path delay, setup/hold requirement, uncertainty U. 같은 주기의 단순 single-cycle setup model:
arrival_max = L + tCQ_max + tDATA_max
required_setup = C + T − tSETUP − Usetup
setup slack = required_setup − arrival_max.
Hold model:
arrival_min = L + tCQ_min + tDATA_min
required_hold = C + tHOLD + Uhold
hold slack = arrival_min − required_hold.
실제 STA의 clock edge pair, clock pessimism removal, propagated clock delay 및 timing corner는 이 단순식보다 복잡하다.

예시 T=10 ns, L=.4 ns, C=.7 ns, tCQ_max=.8 ns, tDATA_max=8.1 ns, tSETUP=.3 ns, U=.2 ns:
arrival=9.3 ns, required=10.2 ns → setup slack=.9 ns.
동일 예시 min tCQ=.15 ns, tDATA=.12 ns, hold=.10 ns, U=.05 ns:
arrival=.67 ns, required=.85 ns → hold slack=−.18 ns.
Setup PASS인데 hold FAIL이 가능하다. Clock period만 늘리면 setup에는 도움이 될 수 있지만 동일 edge의 hold 문제를 자동으로 해결하지 않는다.

### 2.2 Skew, jitter와 uncertainty
Capture clock이 늦게 도착하는 positive skew는 단순 setup 식에서 여유를 늘릴 수 있지만 hold requirement를 더 어렵게 만들 수 있다. Jitter는 edge timing variation, skew는 두 clock arrival의 차이, uncertainty는 STA 모델에서 고려하는 시간적 불확실성이다.
UG906 2026.2 [3]는 Vivado의 computed jitter/phase error와 user-defined uncertainty를 구분한다. AMD는 보수적인 내장 delay/jitter 모델 위에 기능 보장을 이유로 무조건 추가 uncertainty를 더하는 것을 권장하지 않는다. 필요한 margin과 최적화 목적의 overconstraint는 설계 요구 및 적용 범위를 명시한다. Generated clock에 user uncertainty가 자동 전달된다고 가정하지 않는다.

## 3. XDC: 물리적 계약을 작성한다
XDC는 단순히 WNS를 양수로 만들기 위한 옵션 파일이 아니다. Board clock, external device timing, interface protocol, clock domain relation을 STA tool에 전달하는 계약이다.

| constraint | 목적 | 검토 |
|---|---|---|
| create_clock | primary/virtual clock period 및 waveform | 정확한 source port/pin |
| create_generated_clock | 분주/변환 clock 관계 | master/source, edge relation |
| set_input_delay | external launch와 FPGA input의 relative timing | min/max, board skew |
| set_output_delay | FPGA output과 external capture의 timing | receiver setup/hold, board delay |
| set_clock_groups | clock domain relation | 비동기/배타성의 근거 |
| set_false_path | 기본 timing 분석 대상에서 제외 | 실제 functional path가 누락되지 않는지 |
| set_multicycle_path | capture edge 관계 변경 | enable/protocol과 setup/hold edge |
| set_max_delay/min_delay | specific path의 delay bound | overriding scope, CDC implementation intent |

UG903 [4]는 primary clock을 실제 tree root에 정의하는 원칙을 설명한다. 특히 7-series와 UltraScale/Versal의 transceiver-derived clock 처리가 다를 수 있으므로 기존 보드 XDC를 신제품에 복사하지 않는다.
다음은 자체 RTL에 clk 포트가 존재한다고 가정한 최소 예시다. Board pin, voltage standard 및 external delays는 board schematic/datasheet를 확인하기 전에는 채우지 않는다.

~~~tcl
# Illustrative only: example design has a 100 MHz input clock.
create_clock -name sys_clk -period 10.000 [get_ports clk]
~~~

### 3.1 I/O constraint의 유도
System-synchronous interface에서 external device의 output delay tCO와 board data-clock skew를 포함해 input timing을 정의한다. receiver에서 필요한 setup/hold와 board delay를 output timing으로 반영한다. Source-synchronous DDR interface는 forwarded strobe, rising/falling edges, lane skew가 별도다.
UG903 [5]에 따라 input delay는 clock/data phase에 따라 양수 또는 음수가 될 수 있다. 임의의 0 ns I/O delay를 넣어 unconstrained warning을 제거하지 않는다. Board schematic, clock distribution, device data sheet 및 timing diagram을 evidence로 남긴다.

### 3.2 Multicycle path
예를 들어 두 register가 공통 enable에 의해 2 cycles마다 데이터를 launch/capture하고 중간 cycle에는 capture가 금지된다는 설계 계약이 성립하는 경우 setup edge를 이동하는 근거가 있을 수 있다. 단순히 combinational path가 느리다는 이유로 multicycle을 지정해서는 안 된다. UG903 2026.2 [6]는 setup edge 변경이 hold relation도 바꿀 수 있음을 설명한다. 기존 hold 관계 유지 여부를 actual edge analysis로 판단한다.
같은 clock, 통제된 2-cycle enable의 가상 관계에서 setup period 10 ns가 20 ns로 늘 수 있다. 그러나 enable logic이 한 cycle에도 capture를 허용한다면 실제 function에 맞지 않는 제약이 된다. 반드시 waveform/assertion 및 endpoint-specific exception coverage로 검증한다.

### 3.3 False path와 CDC
asynchronous clock 사이를 단순 single-cycle synchronous STA로 분석하는 것은 올바른 요구가 아닐 수 있다. 그렇다고 false path를 선언하면 metastability나 multi-bit coherency가 해결되는 것은 아니다. 해당 crossing에 sync FF, handshake, asynchronous FIFO, gray pointer 또는 protocol-specific architecture가 존재해야 한다. 특정 CDC의 max skew 또는 datapath bound가 필요하면 해당 architecture 문서를 따른다.
UG906 [7]의 report_cdc는 crossing 구조를 검사하며 timing slack report와 목적이 다르다. 실제 functional CDC와 reset domain crossing을 separately review한다.

## 4. Timing summary를 읽는 순서
| field | 의미 |
|---|---|
| WNS | analyzed setup 경로 중 worst negative slack 관련 summary 값 |
| TNS | 음수 setup slack의 합계(툴 정의 endpoint 기준) |
| WHS | worst hold slack |
| THS | 음수 hold slack의 합계 |
| failing endpoints | violation의 수, path count와 다를 수 있음 |
| unconstrained paths | 제대로 timing되지 않은 path의 증거 |
| clock interaction | domain relation |
| methodology/DRC | 구조·설정·rule 문제 |

예시 setup slacks [0.8,0.4,-0.2,-0.6] ns이면 단순 worst slack=−0.6 ns, negative sum=−0.8 ns, failing 2. 실제 Vivado TNS는 endpoint/group reporting 기준을 확인하며 임의 path list의 sum과 동일하다고 가정하지 않는다.
Timing report의 Path Requirement가 이상한지 먼저 확인한 뒤 logic delay와 net delay, fanout, placement 및 clock skew를 분리한다. UG906 [8]은 7-series LUT delay가 net delay에 포함되는 reporting 차이도 설명한다. 그러므로 series별 logic/net ratio를 그대로 비교하지 않는다.

## 5. Timing closure: RTL, placement, routing을 분리해 해결
~~~mermaid
flowchart TD
 A["Timing failure"] --> B{"Constraint and clock relation valid?"}
 B -->|No| C["Correct design contract"]
 B -->|Yes| D{"Dominant cause"}
 D --> E["Logic depth / dependency"]
 D --> F["Net delay / fanout / congestion"]
 D --> G["Clock relation / hold issue"]
 E --> H["Pipeline / suitable DSP/BRAM / architecture"]
 F --> I["Placement / replication / routing review"]
 G --> J["Review min-delay, clocking and implementation"]
 C --> R["Re-run implementation and all required reports"]
 H --> R
 I --> R
 J --> R
 R --> V["Functional regression + post-route sign-off"]
~~~

### 5.1 Pipelining
가상의 combinational chain 12 ns가 10 ns target을 만족하지 못한다고 하자. 동일한 delay를 6 ns씩 두 stage로 분할하면 each stage에 tCQ/setup/uncertainty overhead가 다시 들어가지만 timing closure 가능성이 늘어난다. Pipeline은 latency가 1 cycle 늘 수 있으며 II=1의 streaming throughput을 유지할 수 있다. Backpressure, packet boundary, sideband, reset 및 valid alignment를 함께 변경해야 한다.
Fmax 개선을 위해 stage를 추가했는데 DMA descriptor completion이나 packet length가 1 cycle 어긋나는 경우 post-silicon에서 기능 오류가 발생할 수 있다. scoreboard는 cycle count만이 아니라 accepted transaction sequence를 비교한다.

### 5.2 Fanout와 congestion
High-fanout reset/enable/control net, wide mux, SLR crossing 및 지역 resource 밀집은 routing delay를 악화할 수 있다. fanout replication, logic hierarchy, local placement 및 clock resources를 제품의 적합한 방법으로 검토한다. 무조건 floorplan을 고정하거나 logic duplication을 늘리면 area/clock/power 비용이 발생할 수 있다.
UG906 [9]는 QoR suggestion, intelligent design runs(IDR), floorplanning, hold 문제 검토를 소개한다. IDR은 timing-focused implementation exploration이며 compile time과 power가 최우선 목표는 아니다. 실제 sign-off에서 methodology warning 및 full routed state를 함께 확인한다.

## 6. Vivado read-only analysis 절차
본 문서의 Tcl 예시는 정상적으로 생성되고 열린 own-design checkpoint를 분석하는 방법이며 실제 Vivado 실행을 하지 않았다. 설치 version의 help 및 output schema를 확인한다. 아래 report는 hardware에 쓰거나 장치를 조작하지 않는다.

~~~tcl
# In Vivado Tcl console, with an appropriate own design already open.
report_timing_summary -delay_type min_max -report_unconstrained
report_clocks
report_clock_interaction
report_cdc
report_exceptions
report_methodology
report_drc
report_utilization
~~~

보고서별 raw output 및 tool version, device/part, design checkpoint hash, constraint hash, bitstream hash를 같은 manifest에 연결한다. 일부 report의 scope와 옵션은 open design phase 및 tool version에 따라 다를 수 있다. Timing summary가 PASS여도 unresolved required CDC, unconstrained interface, missing hardware validation이면 release HOLD로 유지한다.

## 7. AXI Stream에서 자주 만나는 실제 검증 문제
사용자의 AX7015B 프로젝트와 관련된 일반적 사례다. 현재 RTL에서 해당 bug가 존재한다고 단정하지 않는다.
| 관측 | 가능한 정상/비정상 원인 | 추가 evidence |
|---|---|---|
| READY가 늦게 올라옴 | registered backpressure, FIFO occupancy | VALID/READY와 queue 상태 |
| VALID=1, READY=0 중 DATA 변화 | protocol contract 위반 가능 | stable payload assertion |
| DMA data mismatch at packet end | TLAST/TKEEP alignment, count | accepted beats와 golden bytes |
| warm reset 후 첫 packet 오류 | reset release order, stale descriptor | reset sequence와 state |
| simulation PASS, hardware FAIL | clock constraints, CDC, physical delay, environment | post-route STA/CDC/ILA |
| 특정 build에서만 fail | implementation margin, artifact mismatch | same input/hash, timing reports |

Handshake는 clock edge에서 VALID && READY가 동시에 참인 경우만 acceptance로 count한다. Payload에는 DATA와 관련 sideband(TLAST/TKEEP 등)가 포함된다. Stall이 존재할 때 순서와 값이 보존되어야 한다. 실제 AXI spec의 세부 조항을 확인하며 모든 인터페이스에 동일 latency를 가정하지 않는다.

## 8. 교육 실습과 검증 매트릭스
[로컬 모델](amd_system_models.py)은 setup/hold arithmetic, negative slack summary, pipeline model을 검산한다. [실행 기록](AMD_심화_16-20_검증기록.md)에서 실제 로컬 실행 범위를 확인할 수 있다. 실물 FPGA timing closure는 아래 별도 단계가 필요하다.
| Gate | 증거 |
|---|---|
| STA-01 | exact clock roots and constraints |
| STA-02 | I/O timing derived from actual interface |
| STA-03 | setup/hold across required corners |
| STA-04 | unconstrained path review |
| STA-05 | CDC structures and reset relationships |
| STA-06 | justified, scoped timing exceptions |
| STA-07 | routed netlist and DRC/methodology review |
| STA-08 | functional regression with backpressure |
| STA-09 | bitstream/firmware/driver manifest |
| STA-10 | own-board repeated functional validation |

## 공식 참고 자료
1. [UG906 2026.2 Timing Analysis](https://docs.amd.com/r/en-US/ug906-vivado-design-analysis/Timing-Analysis)
2. [UG906 Timing Summary Report Section](https://docs.amd.com/r/en-US/ug906-vivado-design-analysis/Report-Section?tocId=vVeHq8WF6gdbSFOBdBakgg)
3. [UG906 Clock Uncertainty](https://docs.amd.com/r/en-US/ug906-vivado-design-analysis/Clock-Uncertainty)
4. [UG903 2026.2 Primary Clocks](https://docs.amd.com/r/en-US/ug903-vivado-using-constraints/Primary-Clocks?contentId=HJ0RnH6vwjWJL6urQl9RKg)
5. [UG903 Input Delay](https://docs.amd.com/r/en-US/ug903-vivado-using-constraints/Input-Delay?contentId=Z46Cdk0ldBLEAbSu2mfmlw)
6. [UG903 Multicycle Paths](https://docs.amd.com/r/en-US/ug903-vivado-using-constraints/Multicycle-Paths)
7. [UG906 Report Clock Domain Crossings](https://docs.amd.com/r/en-US/ug906-vivado-design-analysis/Report-Clock-Domain-Crossings)
8. [UG906 Category 1: Timing](https://docs.amd.com/r/en-US/ug906-vivado-design-analysis/Category-1-Timing)
9. [UG906 Implementation Analysis and Closure Techniques](https://docs.amd.com/r/en-US/ug906-vivado-design-analysis/Implementation-Analysis-and-Closure-Techniques?contentId=CoO7bBS5hnsTPf0aAa1Gmg)

**결론:** 타이밍 closure는 제약의 숫자를 만족시키는 작업이 아니라 실제 회로의 clock/data contract를 정확히 모델링하고 모든 필요한 경로를 구현·검증하는 업무다. Constraints를 완화하는 것은 설계 증거가 있을 때만 정당하다.
