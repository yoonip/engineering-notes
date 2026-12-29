# SK하이닉스 차세대 메모리 소자·DTCO·STCO Engineering Review

2026-12-29 | [HBM4E 통합 리뷰](skhynix-hbm4e-engineering-review-20261229.md). 공개 자료와 독립 기술 검토이며 내부 설계/실측은 아니다.

## 1. IEDM 2026: 제품이 아니라 기술 선택을 연구하는 단계

12월 15일 공식 기조 발표에서는 주변회로 wafer bonding과 DTCO, STCO가 연결되었다 [1]. 소자 연구, 회로·패키징, LLM 시스템 평가까지 12개 발표가 소개되었다. 이는 모든 기술이 HBM4E에 적용되었거나 양산되었다는 뜻이 아니다.

| 발표 주제 (공식 뉴스룸의 명칭을 요약) | 기술 가설 | 리더 리뷰 질문 |
|---|---|---|
| AI memory platform keynote | 공통 cell과 응용별 peripheral | SKU 증가가 검증 비용을 얼마나 늘리는가 |
| HBM design challenges | 설계·적층·인터페이스 공동 최적화 | worst-case timing/power/thermal budget |
| 176-layer 4D ferroelectric NAND | 고적층 강유전체 저장 | retention/endurance/distribution, read disturb |
| 4F² vertical-gate capacitor-less DRAM | 면적/공정 복잡도 개선 | sensing window, retention tail, cell variation |
| Low-voltage HZO film | 분극과 전압의 동시 최적화 | film uniformity, cycling, leakage |
| MILC channel integration in NAND | channel current/reliability 개선 | grain variation, Vt tail, array compatibility |
| Floating-gate PLC NAND | 5 bits/cell 고밀도 | 32-state separation, ECC margin, lifetime |
| 40nm gate-oxide FinFET for NAND | 주변회로 device optimization | high-voltage reliability, area |
| Unified ferroelectric Monte Carlo model | 변동성의 회로 모델화 | independent data calibration, extrapolation |
| PIM/PNM attention | data movement 감소 | numerical equivalence, cost per token |
| HBM thermal/mechanical challenges | 적층·패키지 thermomechanical | warpage, hotspots, lifetime |
| 16-Hi HBM STCO on LLM serving | device-to-service 공동 최적화 | model validity, workload shift, cost/availability |

발표 제목·분야는 [1]에 근거. 각 논문의 전문/원시 데이터는 확보하지 못했으며 개별 성과를 재현했다고 주장하지 않는다.

## 2. Cell과 peripheral circuit 분리

전통적 셀과 주변회로를 동일 웨이퍼에서 함께 제조하면 열 공정 순서·고전압 소자·설계 규칙·배선 등에서 상호 제약을 받는다. 셀 웨이퍼와 주변회로 웨이퍼를 별도로 제조해 접합하는 방식은 공정 선택을 분리할 수 있다.

```mermaid
flowchart TD
    A[Cell wafer density retention] --> C[Wafer bond interface]
    B[Peripheral wafer timing power voltage reliability] --> C
    C --> D[Integrated memory die]
    D --> E[HBM stack and base die]
    E --> F[Accelerator package]
    F --> G[Application SLO]
    G -. requirements .-> A
    G -. requirements .-> B
```

공식 발표는 DRAM에 POC(Peri-on-cell)와 vertical gate DRAM, NAND에 wafer-bonded PUC(Peri-under-cell) 접근을 소개했다 [1]. POC/PUC는 상대 위치·통합 방식을 설명하며 HBM base die와 동일 개념이 아니다. 3D NAND의 수직 셀 층, monolithic 3D DRAM의 셀 층, TSV로 쌓는 HBM die 층도 서로 다른 스케일의 적층이다.

**공정 이점의 조건:** logic 유래 RMG, FinFET 등을 주변회로에 적용할 수 있어도 DRAM/NAND의 다양한 전압, retention, sense amp mismatch, high-voltage stress 조건에 맞게 재설계해야 한다. 웨이퍼 간 overlay, bonding void, surface planarity, contact resistance, alignment 및 두 wafer 수율의 결합은 새로운 비용이다. 저전압 로직에서 얻은 speed gain을 전체 DRAM read latency로 그대로 환산하면 안 된다.

## 3. DTCO: local PPA 최적화에서 product optimum으로

DTCO(Design-Technology Co-Optimization): 공정, transistor characteristics, interconnect RC, cell layout, circuit topology, timing, power, area, reliability를 공동 최적화한다. 목표 함수 예시: minimize E_access, area/bit and timing; constraints: retention/BER, PVT margin, manufacturability. 설계 변경마다 device model–SPICE–STA/extracted RC–array test correlation을 관리한다.

공식 기조 발표는 DTCO를 적용한 I/O 속도 약 15% 개선(트랜지스터 단독 개선 대비) 및 AI 도입 workflow 시간 약 35% 단축을 소개했다 [1]. 제품 HBM4E 전체 throughput +15%, fab cycle time -35% 또는 모든 연구팀에 보장되는 효과가 아니다. 분모, test setup, baseline workflow, automation coverage, false-negative review rate가 필요하다.

## 4. STCO 논문 분석: 16-Hi 가상 HBM과 LLM

논문: System-Technology Co-Optimization Platform for Next-Generation High-Bandwidth Memory on Server-Scale LLM Serving System. 2026-12-15 현지 발표, 12-17 뉴스룸 [2]. 회사·대학 공동 연구.

| 단계 | 입력 | 출력 | 검증 요구 |
|---|---|---|---|
| TCAD | device geometry, measured silicon/AOS/HZO | IV/CV/leakage/charge | calibration/holdout, 온도 |
| SPICE | device model, OpenDRAM PDK | cell/array operation, latency, energy | PDK 범위, corner, mismatch |
| Cascaded analytical | physical/circuit parameter | tRCD류 array timing, 16-Hi 성능·용량 | residual distribution, extrapolation |
| LLMServingSim | HBM model, trace, GPU configuration | throughput, latency, memory-energy efficiency | trace representativeness, offload, scheduler |

뉴스룸은 두 H200 GPU와 HBM3E baseline, Llama-3.1-70B, ShareGPT 요청 데이터를 이용한 시뮬레이션을 설명한다. GPU compute energy는 제외했으므로 보고된 TPJ를 전체 서버 전력 효율로 해석하면 안 된다. 16-Hi 연구 모델은 8-Hi HBM4E 양산품과 다르다.

| 후보 | 비교 해석 | 기술 리스크 |
|---|---|---|
| Silicon 3D DRAM | 가장 빠른 charge-sharing: 0.9ns 보고 | refresh, cell scaling, thermal/process integration |
| AOS 3D DRAM | 저누설, refresh overhead 감소 가능; tcs 1.92× | mobility/contact, read latency, bias stability |
| AOS 3D FeRAM | nonvolatile, 높은 용량 잠재력; tcs 2.27× | polarization cycling, plate-line energy, endurance |

tcs는 전체 access latency가 아니다. 단순 환산 0.9×1.92=1.728ns, 0.9×2.27=2.043ns. 연구에서 premium 소규모 batch의 AOS DRAM TPJ 최대 22% 개선, 고동시성 free-tier의 FeRAM 6.28 tokens/J 및 2.3배 baseline을 소개한다 [2]. 조건부 모델 결과다. 실제 die qualification/양산 성능을 입증하지 않는다. FeRAM의 plate-line driving, read restore, temperature-dependent retention, endurance가 별도 연구 과제다.

## 5. 연구 재현성 심사와 후속 실험 설계

실제 연구 수치를 재현하려면 논문 본문, 모델 파라미터, raw device data, OpenDRAM PDK version, simulator commit, ShareGPT preprocessing, GPU baseline config가 필요하다. 모두 확보된 상태가 아니다. 공개 숫자만 역산해 원 논문을 재현했다고 표시하지 않는다.

권장 factorial sweep: device temperature × read/refresh energy × stack capacity × sequence length × concurrent requests × KV cache precision × offload bandwidth/latency × scheduler. 각 조합에 대한 tokens/s, p50/p95/p99 TTFT(첫 토큰 지연), TPOT(후속 토큰 간 지연), SLA-qualified goodput, memory Joules/token, total-server Joules/token을 별도로 기록. 모델 오차는 train/calibration과 held-out measurement를 분리하여 평가한다. sensitivity ranking을 제시하고 Pareto front가 다른 workloads에서 얼마나 바뀌는지 검증한다.

판정 기준: 동일 quality·SLO에서 energy와 capacity trade-off가 baseline 대비 Pareto-improvement인지, process maturation과 yield가 시스템 이득을 상쇄하지 않는지. 제품화 gate는 모델 적합성 → test-chip → array → stack → accelerator system → customer qualification 순으로 별도 증거를 남긴다.

## 출처

- [1] SK hynix IEDM keynote, 2026-12-15: https://news.skhynix.com/en/keynote-speech-in-iedm-2026/
- [2] SK hynix STCO, 2026-12-17: https://news.skhynix.com/en/hbm-stco-in-iedm-2026/
- [3] HBM4E production: https://news.skhynix.com/en/mass-production-hbm4e/

[계산 실험](skhynix-hbm-model-20261229.mjs) | [양산 검증](skhynix-qualification-20261229.md)
