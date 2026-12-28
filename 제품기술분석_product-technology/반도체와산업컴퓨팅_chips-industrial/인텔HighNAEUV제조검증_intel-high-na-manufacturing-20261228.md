# Intel 기술 리뷰 IV-A — High-NA EUV, 공정 변경, 수율 및 제조 Qualification

기준일 2026-12-28. Intel의 실제 내부 설계·제조 데이터가 아닌 공개자료 기반 독립 기술 리드 관점의 리뷰. 수식의 가상 입력은 MODEL, 공식 제조사 발표는 VENDOR, 검증 항목은 PROPOSED. 실제 웨이퍼를 계측하지 않았다.

## 1. 2026년 7월 15일의 의미

ASML의 [공식 발표 A1]은 Intel Foundry가 일부 Core Ultra Series 3(Panther Lake) 제품을 EXE High-NA EUV로 양산하기 시작했고, Oregon의 18A 특정 레이어에서 NXE와 EXE의 dual qualification 및 NXE에 상응하는 수율을 달성했다고 설명한다. 고객에게 제품이 출하되고 있다는 공급사 발표다.

| 주장 | 근거 수준 | 한계 |
|---|---|---|
| 특정 18A 레이어 High-NA 적용 | ASML 2026-07-15 발표 | 레이어명·개수 미공개 |
| 일부 Panther Lake 양산·출하 | ASML 발표 | 전체 제품 구성의 비율 미공개 |
| NXE와 맞는 수율 | ASML 발표 | 절대 수율·lot별 통계 미공개 |
| 향후 공정 활용 | 협력 방향 | 14A의 전 레이어 적용을 확정하지 않음 |

Dual qualification은 지정 공정에서 두 장비 플랫폼으로 생산할 수 있다는 의미로 읽어야 한다. 마스크, resist, dose, process control, inspection의 세부 제조조건까지 동일하다는 의미가 아니다. 공정 이름 18A(명명상 1.8nm)와 lithography resolution 8nm도 서로 다른 개념이다.

## 2. Optical lithography의 물리

NA=n sin(theta), n은 광학계 주변 매질의 굴절률, theta는 집광 각도. EUV는 13.5nm 파장과 반사 광학계를 사용한다. Rayleigh 근사:
- CD ≈ k1 × lambda / NA
- DOF ≈ k2 × lambda / NA²
- CD는 여기서 해상도 특성 길이, DOF는 초점 심도. 실제 패턴 종류와 공정의 k1/k2는 다르다.

같은 lambda, k1/k2를 가정하면 EXE/NXE의 CD 비=0.33/0.55=0.6; DOF 비=0.36. 해상도는 좋아지나 초점 허용 범위가 줄어드는 trade-off가 있다. 다음은 임의 k1=0.4, k2=0.5를 사용하는 MODEL이며 장비 사양이 아니다.

| NA | CD 예제 nm | DOF 예제 nm |
|---|---:|---:|
| 0.33 | 16.36 | 61.98 |
| 0.55 | 9.82 | 22.31 |

ASML EXE:5000의 공개 해상도 8nm는 제조사 SPEC [A2]이다. 위 9.82nm 근사와 섞지 않는다. pitch, half-pitch, isolated CD, gate length, node label은 구분한다.

```mermaid
flowchart LR
  S[EUV source] --> M[Reflective mask]
  M --> P[Projection mirrors]
  P --> W[Resist on wafer]
  W --> D[Develop and transfer pattern]
  D --> I[CD / overlay / defect metrology]
  I --> C[Process control and correction]
  C --> W
```

## 3. High-NA의 장점과 비용

ASML [A2,A3]은 0.55NA, anamorphic optics, half exposure field 및 개선된 imaging contrast를 설명한다. NXE의 0.33NA에 비해 더 작은 구조를 한 번의 노광으로 구현할 가능성이 있어 일부 multi-patterning 단계를 줄일 수 있다. 다만 mask constraints, stitching 가능성, 노광 필드 크기, resist sensitivity, focus, overlay, stage speed, pellicle, dose와 defect density가 경제성에 영향을 준다.

| 지표 | 유리한 방향 | 확인 필요 |
|---|---|---|
| resolution | CD 감소 | 실측 pattern fidelity |
| focus | 허용 오차 축소 | wafer height map, focus uniformity |
| overlay | multi-patterning 감소 가능 | NXE/EXE matching, interlayer errors |
| stochastic | contrast 개선 가능 | missing/bridged features, tail |
| field | 기존 reticle 활용 | half-field product constraints |
| productivity | 공정 단계 감소 가능 | uptime, dose, exposure time, rework |
| economics | cycle-time 및 cost 절감 가능 | good-die cost, tool availability |

### 3.1 Throughput 모델

시간당 wafer 수만으로 공정 경제성을 판단할 수 없다. 예제: NXE 두 노광 단계가 각각 wafer당 20초, 추가 공정이 30초이면 단순 합 70초. EXE 단일 단계 35초 + 추가 10초이면 45초. 이론 cycle-time ratio=70/45=1.56. 실제 fab의 queue time, litho 장비 공유, inspection, etch/deposition, uptime, batch size가 포함되지 않는다. 이 수치는 Intel/ASML 장비의 실측이 아니다.

wafer당 처리비 C, gross dies N, functional yield Y라면 good-die cost=C/(N×Y). 예: 15,000 단위비용, 500 gross dies, Y=0.8→37.5; Y=0.9→33.33. 실제 비용은 amortization, packaging/test, bin, scrap, rework 등 포함. 높은 장비 가격이 곧 높은 good-die cost라는 결론을 낼 수 없다.

### 3.2 Defect density와 yield

가장 간단한 Poisson 모델 Y=exp(-D0×A). D0 단위 defects/cm², A 단위 cm². A=2cm², D0=0.1→81.87%, D0=0.2→67.03%. systematic defect, clustering, critical area, redundancy, repair 및 parametric yield는 반영하지 않는다. Intel 실제 defect density가 아니다.

절대 수율이 공개되지 않았으므로 NXE와 EXE의 상대 차이에 대한 신뢰구간도 계산할 수 없다. 동등성 검정은 사전 정의한 equivalence margin, 표본 수, lot 분포, 동일 제품 조건이 필요하다.

## 4. 공정 변경 Qualification: 제안

```mermaid
flowchart TD
  B[Qualified NXE baseline] --> P[Split-lot NXE vs EXE]
  P --> M[Inline metrology]
  M --> E[Electrical test structures]
  E --> W[Wafer sort and binning]
  W --> K[Package test]
  K --> S[System characterization]
  S --> R{Qualification requirements met?}
  R -- No --> H[Hold / investigate]
  R -- Yes --> L[Controlled release and lot monitoring]
```

### 4.1 공정 레벨

| ID | 측정 | 요구 증거 |
|---|---|---|
| F01 | CD 및 critical pattern fidelity | wafer/site distribution, target deviation |
| F02 | focus/dose window | calibrated focus-exposure matrix |
| F03 | interlayer overlay | distribution and excursion history |
| F04 | stochastic missing/bridged features | defect classifications and sample plan |
| F05 | line edge/width roughness | measurement repeatability |
| F06 | mask/reticle consistency | revision, inspection, tool matching |
| F07 | process transfer | post-etch geometry vs litho pattern |
| F08 | tool drift | SPC and excursion traceability |
| F09 | split-lot yield | lot-level and wafer-level comparison |
| F10 | manufacturing cost | good-die cost, cycle time, rework |

### 4.2 Device 및 제품 레벨

| ID | 측정 | 요구 증거 |
|---|---|---|
| F11 | device IV and leakage | process corners and distribution |
| F12 | SRAM read/write/retention | Vmin distribution at approved PVT |
| F13 | ring oscillator/path delay | timing correlation |
| F14 | wafer-sort functional results | die-map, bin, lot |
| F15 | post-package parametric | package and system baseline |
| F16 | CPU/NPU/GPU workload correctness | independent reference |
| F17 | IO and memory integration | approved functional/compliance reports |
| F18 | lifetime qualification | approved reliability acceleration model |
| F19 | change control | process version, affected product matrix |
| F20 | field monitoring | lot/serial/return traceability |

모든 항목은 외부 리뷰어가 제안한 것이며 실제 Intel test plan이나 실행 결과가 아니다. 각 acceptance criterion은 product specification, qualified process limit 및 measurement uncertainty에서 도출해야 한다.

### 4.3 Measurement system analysis

실제 장비의 repeatability와 reproducibility를 분리한다. wafer edge/center, across-wafer, wafer-to-wafer, lot-to-lot, tool-to-tool 분산을 조사한다. 같은 wafer에서 여러 지점을 측정하는 것은 독립 lot을 확보하는 것과 다르다. 수율 평균뿐 아니라 worst bin, rare excursion, timing/voltage guardband의 tail이 중요하다.

SPC example: independent normal in-control 가정에서 μ±3σ를 벗어나는 관측 확률은 약 0.27%. 1,000개 독립 점이면 기대 2.7개. 실제 공정은 비정규, autocorrelation, shift, lot effect가 있으므로 단순 한계선과 실제 product spec을 동일하게 보지 않는다. Process capability Cpk=min((USL−μ)/(3σ),(μ−LSL)/(3σ))는 안정적인 공정의 분포와 양측 규격이 있을 때 해석한다.

## 5. Testability와 post-silicon의 경계

DFT는 제조 결함을 검출할 접근성과 패턴을 설계 단계에 반영한다. scan/ATPG, memory BIST, boundary scan, wafer probe, package test는 역할이 다르다. stuck-at/transition fault coverage는 해당 fault model의 coverage이지 모든 field defect의 coverage가 아니다.

| 방식 | 주 목적 | 한계 |
|---|---|---|
| scan/ATPG | modeled logic faults | functional timing and analog corners 전체를 대체 못함 |
| MBIST | embedded memory patterns | system traffic/coherence와 별도 |
| wafer probe | die selection and electrical test | final package effects 제외 |
| final test | packaged product qualification | long field workloads 별도 |
| system-level test | boot/IO/realistic workload | 모든 제조 결함 구조적 커버 불가 |
| reliability | lifetime and stress correlation | 실제 field exposure 추정의 불확실성 |

Post-silicon engineer의 역할은 new process의 영향을 software-visible behavior까지 연결하는 것이다. process split을 모르는 blind sample test, 동일 workload/firmware, thermal and power trace, independent correctness, 실패 lot 분류가 중요하다. 실제 내부 scan access 및 private test modes를 추측하지 않는다.

## 6. Release gate

High-NA 도입의 리드 판단은 장비 해상도만이 아니라 (1) 공정 창, (2) 제품 timing/power, (3) defect/yield 분포, (4) 양산 공급, (5) field reliability 및 traceability를 합친 것이다. 수율 발표만으로 모든 제품의 operating margin이 검증되었다고 결론내리지 않는다.

## 출처

- [A1 ASML, High NA EUV reaches new readiness milestone, 2026-07-15](https://www.investor.asml.com/news-releases/news-release-details/high-na-euv-reaches-new-readiness-milestone)
- [A2 ASML TWINSCAN EXE:5000](https://www.asml.com/en/en/products/euv-lithography-systems/twinscan-exe-5000)
- [A3 ASML TWINSCAN EXE:5200B](https://www.asml.com/en/products/euv-lithography-systems/twinscan-exe-5200b)
- [기존 Intel 18A-P 및 PDK 분석](인텔2026년말심화검증_intel-architecture-qualification-20261228.md)

확인일 2026-12-28. 제조사 발표와 독립 분석·가상 산술을 구분하였다. 실제 레시피, layer별 process window, 수율 원시자료는 비공개 또는 확보하지 못했다.
