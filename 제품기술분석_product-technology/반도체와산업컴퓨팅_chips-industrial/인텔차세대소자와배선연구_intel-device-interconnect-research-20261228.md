# Intel 기술 리뷰 VI-A — CFET·GaN/Si·Ru Airgap·SRAM·소자에서 시스템까지

기준일 2026-12-28. 공개 연구 및 물리 모델을 근거로 작성한 독립 Principal Engineer 관점의 설계 검토. 실제 Intel 소속, 내부 자료, 웨이퍼 측정 또는 양산 승인 보고서가 아니다. 기존 [18A-P 리뷰](인텔2026년말심화검증_intel-architecture-qualification-20261228.md)와 [High-NA 리뷰](인텔HighNAEUV제조검증_intel-high-na-manufacturing-20261228.md)에 이어 transistor/interconnect/power integration의 장기 연구를 분석한다. RESEARCH=연구 시연, MODEL=가상 계산, PROPOSED=검증 제안이다.

## 1. 2026 VLSI 발표의 기술적 의미

| 주제 | 회사가 공개한 결과 | 확인되지 않은 것 |
|---|---|---|
| CFET | 45nm gate pitch의 monolithic vertically stacked inverter | 대형 logic library, SRAM, yield, volume |
| GaN/Si | 300mm monolithic integration과 약 1000 gate 제어 블록 | 제품별 converter efficiency, operating lifetime |
| Ru airgap | 최대 약 35% capacitance 감소 및 Cu 대비 주파수 개선 관측 | 모든 layer, 전체 SoC PPA, 장기 신뢰성 |
| backside-powered GAA | 약 0.5V에서 비교 FinFET 대비 약 30% core frequency 개선 연구 | 제품 전체 보장, 모든 PVT/lot |
| 18A-PT | 3DIC base die 및 backside power에 관한 foundry offering | 고객별 design, qualification, 실제 공급량 |

근거: [A1–A3]. 연구용 inverter가 전체 CPU를 제작했다는 뜻이 아니다. 45nm gate pitch는 transistor gate의 반복 간격이며 gate length, technology-node label, lithography resolution과 다르다. 회사 발표의 특정 조건은 다른 operating point나 제품으로 일반화하지 않는다.

## 2. GAA에서 CFET으로: 수직 밀도의 원리

CMOS inverter는 PMOS pull-up과 NMOS pull-down을 사용한다. 기존 planar/FinFET/GAA의 device placement와 CFET의 vertical NMOS/PMOS 통합은 cell footprint 및 routing에 다른 제약을 준다. CFET는 gate electrostatics를 개선하는 기술만이 아니라 complementary device pair의 placement를 바꾸는 방향이다.

```mermaid
flowchart LR
  I[Input] --> N[NMOS]
  I --> P[PMOS]
  V[VDD] --> P
  P --> O[Output node]
  O --> N
  N --> G[Ground]
  subgraph stack[CFET physical concept]
    U[Upper device]
    B[Lower device]
    U --- B
  end
```

그림은 회로 기능과 수직 배치의 개념이며 실제 Intel cross-section 또는 mask layout이 아니다. 어떤 polarity가 위에 놓이는지는 구체적인 process flow에 따라 다르다.

### 2.1 면적 모델

가상 planar cell footprint의 두 device region이 각각 1 area unit, routing/spacing이 0.8이면 total=2.8. 수직 통합이 device footprint를 1로 공유하더라도 extra vertical contacts/spacing 1.2라면 total=2.2, 면적 감소 21.4%. ideal device-only 50% 감소와 다르다. 실제 library density는 cell height, pitch, pin accessibility, power rail, DRC, utilization, routing congestion을 포함한다.

| 단계 | 필요한 증거 |
|---|---|
| device | top/bottom FET IV/CV, Vt, leakage, variability |
| inverter | VTC, noise margin, delay, static/dynamic power |
| ring oscillator | stage delay and distribution |
| standard cells | multiple functions, pin access, library characterization |
| SRAM macro | read/write/hold margin and yield |
| routed design | DRC/LVS, STA, congestion, power |
| product | functional, PVT, RAS, qualification |

### 2.2 SRAM의 검증이 중요한 이유

6T SRAM의 두 cross-coupled inverter와 access transistor는 저장, 읽기, 쓰기에서 서로 다른 margin을 요구한다. access strength가 높으면 write가 쉬워질 수 있지만 read disturb와 leakage를 고려해야 한다. SRAM cell area가 감소해도 peripheral decoder, wordline driver, sense amplifier, redundancy/ECC, array routing이 macro density를 결정한다. CFET에서 기존 SRAM bitcell이 자동으로 같은 안정성을 갖는다고 가정하지 않는다.

```mermaid
flowchart LR
  A[Address] --> D[Row decoder]
  D --> W[Wordline]
  W --> C[SRAM array]
  C <--> B[Bitlines]
  B <--> S[Sense amp / write driver]
  S --> E[Output / optional ECC]
```

검증 범위: hold static noise margin, read stability, write margin, minimum operation voltage, access time, retention, bit failure distribution, temperature, assist circuits. SRAM의 Vmin은 해당 test pattern, voltage stepping, temperature, pass criterion, sample size에 따라 정의한다. 단일 cell simulation과 million-bit array의 tail은 다르다.

MODEL: 독립적으로 bit가 fail할 확률 p=1e-8, N=1e6 bits일 때 no-fail probability=(1-p)^N≈0.99005. N=1e8이면 ≈0.36788. 실제 SRAM yield는 correlated process variation, redundancy, repair, ECC, fault type, test coverage에 의존한다. 이 숫자는 Intel defect probability가 아니다.

## 3. Ru 배선·airgap: RC scaling의 한계

배선 저항의 단순 모델 R=rho L/A. 정전용량 C는 geometry, dielectric, coupling에 의존한다. 기술 노드가 작아지면 interconnect cross-section 감소와 size effect, barrier/liner fraction 등이 중요해진다. Ru의 bulk resistivity가 Cu보다 낮다는 식으로 단순 설명하지 않는다. 실제 좁은 line의 effective resistance 및 integration flow를 비교한다. Airgap은 인접 배선 간 effective dielectric constant를 낮춰 coupling capacitance를 줄일 기회를 제공하지만 mechanical integrity, process variability, insulation reliability를 확인해야 한다.

MODEL: C_new/C_old=0.65라는 공개 연구의 최대 감소 비율을 단순 계산에 적용. R_new/R_old=0.8/1.0/1.3 가정 시 RC ratio는 0.52/0.65/0.845. R ratio=1/0.65≈1.538이면 단순 RC 이득이 사라진다. 이 식은 distributed network, driver resistance, repeater, via, slew, actual routed design을 반영하지 않는다.

| R ratio (가정) | C ratio | 단순 RC ratio | 감소율 |
|---:|---:|---:|---:|
| 0.8 | 0.65 | 0.52 | 48% |
| 1.0 | 0.65 | 0.65 | 35% |
| 1.3 | 0.65 | 0.845 | 15.5% |
| 1.6 | 0.65 | 1.04 | -4% |

동적 switching energy의 단순 근사 E=C×V²(한 charge/discharge cycle 기준). 동일 V에서 C가 35% 감소하면 해당 capacitance의 switching energy가 35% 감소할 수 있다. 전체 CPU dynamic/idle power의 35% 절감은 아니다. wire delay의 일차 Elmore 모델은 distributed RC tree를 사용하며 단일 R×C보다 실제 placement에 가까울 수 있다.

### 3.1 Qualification

- Kelvin resistance와 chain continuity: line/via 별 분포와 geometry.
- test comb/serpentine: coupling, shorts/opens, capacitance.
- RC extraction vs silicon: timing corner와 model residual.
- signal coupling: simultaneous switching, noise, slew.
- electromigration 및 dielectric lifetime: qualified acceleration model, failure distribution.
- process integration: airgap collapse, CMP/topography, overlay 및 yield.
- routed product: STA corner, critical-path distribution, functional voltage margin.
- change control: layer option, process revision, IP library compatibility.

실제 Intel process recipe와 design rules를 공개 자료 없이 추측하지 않는다.

## 4. GaN/Si: integrated voltage regulation의 의미

GaN은 wide-bandgap power semiconductor로 높은 field/fast switching에 유리한 특성을 갖지만 specific device rating, gate drive, switching losses, thermal path, isolation 및 reliability가 중요하다. Intel 연구는 GaN power device와 silicon digital control의 단일 wafer 통합 가능성을 보여준다 [A1]. 실제 AI rack용 converter 제품 출시는 아니다.

```mermaid
flowchart LR
  P[Input power] --> S[Power switching stage]
  S --> F[Energy storage / filter]
  F --> L[Compute load]
  L --> M[Voltage/current sensing]
  M --> C[Si digital control]
  C --> S
  T[Protection and thermal monitoring] --> C
```

일반 converter block diagram이며 실제 Intel circuit, gate-drive 설정 또는 고전력 장치 제작법이 아니다. power conversion을 load 가까이 두는 IVR의 목표는 전력 전달 경로의 손실 및 transient 대응 개선일 수 있다. conversion loss, local hotspot, passive component integration 및 controllability가 trade-off다.

MODEL: output 100W, efficiency 90%면 input 111.11W, loss 11.11W. efficiency 95%면 input 105.26W, loss 5.26W. 두 경우 동일 output에서 loss가 약 52.6% 감소하지만 input power 자체의 감소는 약 5.26%다. 이 값은 GaN/Si 실측이 아니다.

Loss budget: conduction I_rms²R, switching losses, gate-drive, passive ESR, control and quiescent losses. 실제 component sizing과 safety limits는 공인 제조사 데이터 및 전문 설계에 따른다. 본문은 고전압 실험 절차나 실물 converter 제작 지침을 제공하지 않는다.

## 5. 18A-PT와 3DIC의 시스템 공동 최적화

[A3]은 18A-PT를 backside-powered 3DIC base die 옵션으로 소개하며 TSV와 hybrid bonding의 통합을 강조한다. 공개 최대 density/power/bandwidth-density 개선은 Intel 3-T 대비 회사 비교 조건이며 제품별 실제 성능으로 읽지 않는다.

3DIC에서 base die는 상위 die의 interface, power, clock, test, thermal path에 영향을 미친다. bandwidth density와 link energy뿐 아니라 die-to-die training, assembly yield, repair capability, fault isolation, package thermomechanical stress를 함께 관리한다.

| 설계 축 | 상호 작용 |
|---|---|
| transistor | voltage/frequency, leakage |
| standard cell | area and pin access |
| interconnect | RC, timing, coupling |
| PDN | droop, current density |
| memory | Vmin, density, tail failures |
| package | vertical connectivity, heat flow |
| software | workload, utilization, observed behavior |

## 6. 설계/공정 연구의 release gate — 18개 제안

| ID | 대상 | evidence |
|---|---|---|
| A01 | CFET top/bottom device | IV/CV distribution |
| A02 | inverter logic | VTC/noise margin |
| A03 | ring oscillator | stage delay across PVT |
| A04 | library | routed design and timing |
| A05 | SRAM hold | stability and retention |
| A06 | SRAM write/read | qualified margin |
| A07 | array | bit fail map and repair evidence |
| A08 | Ru lines | measured resistance |
| A09 | airgap | coupling/defect distribution |
| A10 | extraction | model-to-silicon residual |
| A11 | dielectric | qualified lifetime |
| A12 | electromigration | accepted stress model |
| A13 | GaN/Si | functional co-integration |
| A14 | conversion | loss/thermal scope |
| A15 | regulator | approved transient/measurement |
| A16 | 3DIC | package and link evidence |
| A17 | process split | lot-level qualification |
| A18 | system | reference workload and traceability |

모두 PROPOSED. 실제 wafer, FPGA, CPU 또는 power device 시험을 수행하지 않았다. 연구 시연→test chip→characterization→qualified process→volume product→field reliability는 별개 단계다.

## 출처 (2026-12-28)
- [A1 Intel Foundry VLSI 2026 발표](https://www.intc.com/news-events/press-releases/detail/1772/intel-foundry-details-process-milestones-and-future)
- [A2 Intel Foundry, VLSI 2026 process/device discussion](https://community.intel.com/t5/Blogs/Intel-Foundry/Systems-Foundry-for-the-AI-Era/VLSI-2026-Intel-18A-Platform-Momentum-from-Devices-to-Routed/post/1751150)
- [A3 Intel 18A family / 18A-PT](https://www.intel.com/content/www/us/en/foundry/process/18a.html)
- [기존 18A-P/PDK 및 silicon correlation](인텔2026년말심화검증_intel-architecture-qualification-20261228.md)

수치 모델은 실제 측정이 아니다. 내부 layout, 제조 recipe, absolute yield 및 production date는 미공개 범위를 넘어서 추정하지 않는다.
