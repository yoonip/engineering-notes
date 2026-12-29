# Intel 기술 리뷰 VII-E — Intel 3-E·3-T·3-PT·Intel 16·UMC 12nm, 특화 파운드리의 설계와 제품화

기준일 2026-12-29. Intel Foundry와 UMC의 공식 공개 자료에 근거한 독립적인 공정/시스템 engineering review. 기존 14A·18A·High-NA·CFET 연구와 별도로 I/O, RF/analog, mixed signal, 3D base die 및 cost-sensitive applications의 공정 선택을 분석한다. 실제 PDK, wafer data, 공정 recipe, customer tapeout 또는 양산 수율은 확보하지 않았다.

## 1. Foundry portfolio는 가장 작은 node 하나로 결정되지 않는다

| 공정 | 공식 공개 방향 | 상태 해석 |
|---|---|---|
| Intel 3 | FinFET/EUV 기반 general compute | Intel Foundry는 HVM 및 Design Services Node라고 설명 |
| Intel 3-E | 확장 I/O, analog/mixed-signal | family variant |
| Intel 3-T | pass-through TSV 및 3D integration | family variant |
| Intel 3-PT | 이전 variant의 결합, 성능/3D option | 2024 발표에 나온 variant, 현재 customer availability 별도 확인 |
| Intel 16 | FinFET 장점과 simplified back-end design | Fab 24 Ireland HVM으로 공식 소개 |
| Intel/UMC 12nm | FinFET, mobile/RF/networking | 2024 협업 발표, 2027 production start 목표 |

출처 [F1–F4]. 공정 이름이 곧 실제 transistor gate length나 특정 standard cell의 면적을 나타내지는 않는다. Intel 3 family의 모든 variant가 동일 시점에 일반 고객에게 양산 공급된다고 가정하지 않는다. Intel 3의 최신 offering이 Design Services Node라고 소개된 점도 일반 PDK 라이선스/turnkey foundry service와 구분한다.

## 2. Intel 3 및 Intel 3-E/T/PT

Intel의 현재 Foundry 소개 [F1]는 Intel 3이 Intel 4 대비 동전력 조건에서 18% 성능 향상, 최대 8% density 향상을 제공한다고 설명한다. 회사 비교 조건의 숫자이며 모든 회로, PVT, product area에서 동일하지 않다.

Intel 3 family의 2024 개발 소개 [F2]는 I/O와 analog 기능을 확장하는 3-E, TSV 기반 3-T, 해당 기능을 조합하는 3-PT를 기술한다. 이들은 단순히 CPU clock을 높이기 위한 공정 분류가 아니다. mixed-signal integration, high-voltage tolerant I/O, analog model, vertical interconnect 및 packaging co-design이 목적에 포함된다. 구체적인 supply voltage, TSV geometry, density 및 device options는 PDK와 vendor enablement를 확인해야 한다.

```mermaid
flowchart TD
  R[Product requirement] --> L[Compute logic]
  R --> A[Analog / mixed-signal / IO]
  R --> P[3D stack / base die]
  L --> N[Suitable compute process]
  A --> E[IO/analog-optimized process]
  P --> T[TSV-enabled process]
  N --> S[Package and system integration]
  E --> S
  T --> S
```

일반적인 node selection 개념이다. 실제 Intel 제품의 chiplet 배치도나 특정 variant의 제공 기능을 모두 나타내지 않는다.

## 3. Intel 16: 비용·RF·아날로그·I/O 제약

Intel 16은 공정 복잡성 및 back-end rules를 줄이고 FinFET 기반 특성을 활용하는 platform으로 소개된다 [F1]. 대상에는 storage, RF, mmWave, consumer가 포함된다. 최신 leading-edge node보다 저렴할 수 있는지는 mask set, wafer cost, design enablement, die area, yield 및 production volume에 의존한다.

### 3.1 Analog scaling의 제약

Digital logic의 dynamic power는 단순 모델 P≈alpha C V² f로 이해할 수 있다. Analog block은 supply headroom, gain, noise, matching, linearity, passive components, breakdown, isolation 및 ESD에 대한 요구가 다르다. 노드가 작아지면 digital area가 줄 수 있지만 analog area가 같은 비율로 축소된다는 보장은 없다.

MODEL: mixed-signal die 100mm² 중 scalable logic 50mm², analog/IO/passive 50mm². logic area만 0.6배로 축소되면 30+50=80mm², 전체 20% 감소. logic 40% 감소를 전체 die 40% 감소라고 표현하면 안 된다. 실제 floorplan, routing, memory macro 및 pad ring은 추가 제약이다.

### 3.2 RF/analog qualification

| 지표 | 설계 질문 |
|---|---|
| transistor gm/Id, ro | bias 및 gain |
| mismatch | reference, ADC/DAC, differential pairs |
| noise | integrated bandwidth 및 operating point |
| passive quality | inductor/capacitor Q, parasitics |
| RF performance | gain, linearity, noise figure |
| I/O | supported standards, signal/voltage margins |
| isolation | substrate coupling, digital switching |
| ESD/reliability | approved process qualification |

실제 RF transceiver 및 high-power device의 회로/제조 설정을 설계하지 않는다. 제품별 RF standard 및 operating envelope에 따라 전문 lab qualification이 필요하다.

## 4. Intel과 UMC 12nm 협업

2024-01-25 공식 발표 [F3]에서 Intel과 UMC는 12nm process platform을 공동 개발하고 2027년 생산 시작을 예상한다고 밝혔다. 현재 Intel Foundry 페이지 [F1]는 UMC 14nm 14FFC 대비 성능 10% 개선 및 전력 20% 감소를 주장한다. 이 비교의 operating condition과 product mix가 다를 수 있으므로 두 수치가 동시에 달성되거나 전 고객 제품에 적용된다고 가정하지 않는다.

UMC 제품 소개 [F4]는 Intel과의 공동 개발 및 6-track cell architecture를 언급하며 wireless, display, high-speed I/O 및 edge applications를 설명한다. 일반 PDK 또는 customer silicon의 actual availability는 해당 업체에 확인해야 한다. 2027년은 이전 공식 발표의 예정일이지 이미 달성된 양산 일정이 아니다.

### 4.1 Foundry handoff에서 중요한 interface

| 산출물 | 역할 |
|---|---|
| PDK | device model, layer, rules and extraction |
| standard-cell libraries | timing, power, logic behavior |
| SRAM compiler/macros | array and peripheral contracts |
| IO libraries | electrical and interface rules |
| signoff deck | DRC/LVS/extraction and verification |
| reliability criteria | voltage, current, temperature and aging |
| test interface | wafer/package test and binning |
| change-control notice | revision and qualification impact |

PDK version, EDA tool version, library corner, IP release, package BOM을 함께 고정한다. 서로 다른 revision의 timing library/extraction rules를 혼용하면 model-to-silicon correlation이 어려워질 수 있다.

## 5. 3D integration과 TSV: 왜 base die가 별도 최적화 대상인가

TSV는 silicon을 수직으로 통과하는 interconnect 구조다. 3D integration은 die-to-die data, clock, power 및 test connectivity를 제공할 수 있다. pass-through TSV는 상하 interface 연결을 위한 process option이지만 실제 package의 vertical electrical topology 및 active base die 기능은 제품별로 다르다.

```mermaid
flowchart TD
  U[Upper compute or memory die] --> H[Supported vertical bonding interface]
  H --> B[Base die / routing and supported logic]
  B --> V[Vertical interconnect / package substrate]
  V --> S[Board interfaces]
  U -.-> T[Thermal and mechanical path]
  B -.-> T
```

MODEL: 두 die의 functional yield 90%, 95%, assembly yield 98%가 독립이라고 가정하면 완제품 확률 0.9×0.95×0.98=83.79%. Known-good-die selection, actual assembly defect correlation, rework 및 redundancy가 빠져 있다. 실제 Intel yield가 아니다. 여러 die의 개별 수율을 무조건 곱하면 KGD 선별 이후의 assembly yield와 중복 계산할 수 있다. 어떤 조건의 probability인지 먼저 정의한다.

TSV와 bonding의 verification: via resistance/continuity, coupling, alignment, warpage, stress, thermal cycle, die-to-die link, clock skew, power transient, manufacturing test observability. 실물 package characterization은 해당 qualification flow에서 수행한다.

## 6. Cost, yield, area의 가상 모델

일반적인 Poisson defect model Y=exp(−D0×A)에서 A는 cm², D0는 defects/cm². 100mm²(1cm²), D0=0.2라면 Y=0.81873. 80mm², 같은 D0 가정이면 Y=0.85214. 실제 defect clustering, critical area, parametric yield, systematic process defects는 포함하지 않는다.

가상 cost 모델:
- Process X: wafer cost 8000 arbitrary units, gross dies 600, functional yield 0.8.
- Process Y: wafer cost 12000 units, gross dies 850, functional yield 0.85.
- wafer-level cost/good die: X=16.67, Y=16.61.
- package/test/NRE/mask/IP/qualification, depreciation, cycle time, binning 제외.

이는 실제 Intel/UMC 가격 또는 수율이 아니다. 최신 공정의 wafer cost가 높아도 density/yield가 보상할 수 있고, 반대로 mature/specialty 공정의 simplified rules와 안정된 IP가 time-to-market 및 risk에 이점을 줄 수 있다는 개념 설명이다.

### 6.1 NRE break-even

MODEL: option A의 NRE 10M, variable cost 30/unit, option B의 NRE 25M, variable cost 20/unit. 동일 revenue/quality 가정의 비용 손익분기 수량 = (25M−10M)/(30−20)=1.5M units. 실제 project의 cost quotation, design schedule, failure risk, re-spin, procurement terms를 고려해야 한다. NRE 절감이 safety/reliability qualification 생략을 정당화하지 않는다.

## 7. Technology selection 및 qualification matrix

| ID | 검증 | evidence |
|---|---|---|
| F01 | target workload/spec | signed requirements |
| F02 | node/device availability | vendor confirmation |
| F03 | PDK and tools | version matrix |
| F04 | standard cells | timing/power corners |
| F05 | SRAM macro | approved characterization |
| F06 | analog device | gain/noise/mismatch |
| F07 | passive models | extracted and measured |
| F08 | I/O support | electrical spec |
| F09 | ESD/reliability | approved results |
| F10 | substrate coupling | mixed-signal correlation |
| F11 | layout signoff | authorized DRC/LVS |
| F12 | extraction | timing/RC model residual |
| F13 | 3D interfaces | approved TSV/bond data |
| F14 | package stress | qualified mechanical evidence |
| F15 | wafer-level test | sample/lot traceability |
| F16 | yield | defined denominator and data |
| F17 | physical silicon | functionality/PVT characterization |
| F18 | system integration | reference workloads |
| F19 | supply and change control | exact revisions |
| F20 | economic review | quoted cost, volume and risk |

PROPOSED. 실제 foundry PDK, wafer sort, PVT characterization 및 cost quotes를 확보하거나 실행하지 않았다. 특정 공정을 무조건 저렴하거나 고성능이라고 단정하지 않는다.

## 8. 결론

Intel 3-E/T/PT, Intel 16, UMC 12nm의 가치는 최첨단 node와 다른 설계 목적을 충족하는 데 있다. Compute density, analog quality, IO, 3D integration, reliability, cost 및 time-to-market을 함께 평가한다. 제품 리더는 node 명칭보다 qualified IP와 실제 measured product requirements로 결정해야 한다.

## 출처 (2026-12-29)
- [F1 Intel Foundry process portfolio](https://www.intel.com/content/www/us/en/foundry/process.html)
- [F2 Intel Foundry Intel 3 technology and variants, 2024](https://community.intel.com/t5/Blogs/Intel-Foundry/Systems-Foundry-for-the-AI-Era/Intel-Delivers-Leading-Edge-Foundry-Node-with-Intel-3-Technology/post/1607454)
- [F3 Intel and UMC new foundry collaboration](https://www.intc.com/news-events/press-releases/detail/1671/intel-and-umc-announce-new-foundry-collaboration)
- [F4 UMC 12nm process introduction](https://www.umc.com/en/Product/technologies/Detail/12nm)
- [F5 Intel Foundry design software and services](https://www.intel.com/content/www/us/en/foundry/software.html)

교육용 수치 모델과 실제 foundry performance/price/yield를 구분한다. [공통 계산 및 자체 검산 코드](intel-portfolio-vii-20261229-model.mjs).
