# Intel 기술 리뷰 VI-F — Classiq 인수 계획·실리콘 스핀 큐비트·극저온 제어·양자 컴파일

2026-12-28. Intel의 2026-10-26 공식 발표, SEC 공시, 공개 연구 및 일반 양자컴퓨팅 원리에 근거한 독립 기술 리드 리뷰. 기존 Tunnel Falls 개요를 full-stack architecture 및 qualification 관점으로 심화한다. Classiq나 Intel의 내부 설계, 실제 quantum hardware 또는 customer data는 확보하지 않았다.

## 1. 새롭게 공개된 내용과 거래 상태

| 항목 | 근거 |
|---|---|
| Classiq 인수 계약 | 2026-10-26 Intel 공식 발표 [Q1] |
| 인수 대상 | quantum synthesis software platform |
| 거래 구조 | SEC 공시상 약 19억 달러, 조건부 대가 최대 3.5억 달러 [Q2] |
| 완료 예상 | 규제 승인 등 조건부 2027년 상반기 [Q2] |
| 기존 Intel 기술 | silicon spin qubits, cryogenic control, cryoprober, Quantum SDK [Q3] |
| 300mm qubit 연구 | Intel 공정 기반 device의 control/noise trade-off 연구 preprint [Q4] |

인수 계약은 완료된 인수나 통합 제품 출시가 아니다. 계약 금액은 company filing의 approximate consideration이며 실제 closing payment를 확정하지 않는다. 연구 논문의 특정 gate fidelity를 모든 device, two-qubit gate, logical qubit 또는 full algorithm success에 적용하지 않는다.

## 2. Full-stack quantum computing

```mermaid
flowchart TD
  A[High-level problem / algorithm] --> S[Quantum program synthesis]
  S --> C[Logical circuit and resource estimation]
  C --> M[Hardware mapping and compilation]
  M --> P[Control and calibration layer]
  P --> H[Physical spin qubit array]
  H --> R[Measurement and decoding]
  R --> O[Classical result / statistical validation]
  R --> P
```

개념도이며 Classiq나 Intel의 실제 software architecture를 그대로 그린 것이 아니다. Classiq의 high-level synthesis와 Intel의 hardware/control research를 통합하는 경우 algorithm부터 calibrated physical operations까지 contract를 관리해야 한다. hardware-agnostic frontend가 backend-specific gate set, topology, connectivity, noise, timing 및 measurement constraints를 없애지는 못한다.

## 3. Logical circuit과 physical circuit의 차이

Quantum state를 조작하는 gates는 unitary evolution, measurement 및 classical control과 연결된다. 특정 high-level algorithm의 logical gates를 hardware-native gates로 decomposition하고 qubit connectivity에 맞게 mapping/routing할 수 있다. Compiler가 logical function을 보존해도 physical noise로 측정 결과가 달라질 수 있다.

| 비용 | 정의 |
|---|---|
| logical qubit count | algorithm-level resource |
| physical qubit count | hardware devices incl correction resources |
| gate count | compiled operations, defined gate set |
| circuit depth | dependency-constrained layers |
| routing overhead | connectivity and mapping cost |
| measurement shots | sampling uncertainty |
| calibration | time and repeatability of hardware settings |
| error correction | code cycles, decoder, physical-to-logical cost |

Depth가 짧다고 always fidelity가 높은 것은 아니다. native gate error, parallel gate crosstalk, idle error, measurement 및 reset이 중요하다. logical resource estimate를 실제 device availability와 혼동하지 않는다.

### 3.1 Synthetic gate budget

단순 독립 오류 model에서 operation 성공 확률 1−p, N operations 모두 error-free 확률=(1−p)^N. p=0.001에서 N=1000이면 36.77%; p=0.0001이면 90.48%. 실제 quantum gate fidelity, coherent error, correlated noise 및 fault-tolerance가 이 model에 정확히 대응하지 않는다. 특히 평균 gate fidelity를 독립 stochastic error probability로 바꾸어 실측 algorithm success를 주장하면 안 된다.

Classiq/compiler optimization의 실제 검증은 same logical specification, equivalent output distributions, same hardware constraints 및 resource counts를 비교한다. 단일 gate count 감소를 quantum advantage로 해석하지 않는다.

## 4. Silicon spin qubit와 control/noise trade-off

Intel의 300mm silicon-compatible spin qubit 연구는 semiconductor process의 반복성과 scale을 활용하려는 방향이다. Qubit array가 작아질수록 electrostatic confinement, material defects, charge noise, magnetic gradients, crosstalk, control line routing 및 variability가 문제다.

2026-10-30 제출 preprint [Q4]는 Intel 산업 공정 기반 Si/SiGe qubits에서 primitive pi/2 gate fidelity가 99.99% 수준에 도달한 사례를 보고한다. 이는 preprint의 일부 device/operation 결과이며 독립 peer-review 확인이나 모든 gate의 보장값이 아니다. 논문은 micromagnet placement와 전하 잡음 변환, 전기 구동 효율 사이의 trade-off를 다룬다. 큰 separation이 일부 noise coupling을 낮추는 방향과 drive efficiency를 낮추는 방향을 함께 고려해야 한다.

### 4.1 Noise와 scale의 관측 지표

| metric | 해석 |
|---|---|
| charge noise | electrical fluctuation and coupling |
| T1 | relaxation timescale |
| T2* / echo T2 | protocol-dependent dephasing/coherence |
| Rabi frequency | control-driven rotation rate |
| gate fidelity | protocol and gate-specific |
| readout fidelity | measurement classification |
| crosstalk | concurrent operation influence |
| variability | device/wafer/lot distribution |

T1/T2의 개선이 gate fidelity 증가로 자동 변환되지는 않는다. faster control과 noise, pulse error, leakage 및 calibration drift를 공동 검증한다.

## 5. Cryogenic control, Horse Ridge II, cryoprober

Intel quantum research page [Q3]는 Horse Ridge II cryogenic control과 cryoprober, higher-temperature spin-qubit 연구를 소개한다. 이를 현재 상용 million-qubit system 또는 완성된 fault-tolerant product로 해석하지 않는다.

```mermaid
flowchart LR
  A[Room temperature classical control] --> B[Control interfaces]
  B --> C[Cryogenic control electronics]
  C --> Q[Spin qubit array]
  Q --> R[Readout and amplification chain]
  R --> D[Classical calibration and decoding]
  D --> A
```

Cryogenic integration은 cable count, heat load, power budget, signal fidelity, calibration 및 control electronics의 low-temperature characterization을 포함한다. 실제 refrigerator stage, operating temperature, chip dissipation, microwave topology는 해당 설비와 연구자료를 확인한다. 위험한 극저온 장치 구성이나 제어 실험 방법은 제공하지 않는다.

MODEL: 독립적인 control channel당 열부하 1mW를 가정하면 100개 channel=100mW. 실제 cryogenic stage의 cooling capacity, thermal conduction, multiplexing, duty cycle 및 electronics의 위치를 반영하지 않은 단순 산술이다. 장비 설계값이 아니다.

## 6. 측정의 통계: shots와 uncertainty

Quantum measurement는 반복 shots의 결과 분포를 검증한다. Bernoulli independent model에서 p 추정의 standard error는 sqrt(p(1−p)/n). p=0.5, n=1000이면 약0.01581. normal approximation 95% half-width≈0.0310. p가 매우 작거나 표본이 적으면 exact/binomial 또는 Wilson interval이 적합할 수 있다. calibration drift와 correlation이 있으면 independent shot model은 한계가 있다.

Hardware randomized benchmarking, process characterization 및 algorithm-level tests는 각각 다른 범위의 oracle이다. ideal circuit simulation의 distribution과 measured distribution을 비교할 때 total variation distance, confidence interval, readout bias, shot count, compilation version을 보고한다. postselection된 결과의 분모를 공개한다.

## 7. 실행 가능한 고전 상태벡터 예제 (미실행 예시)

아래는 2-qubit Bell state의 이상적인 probability를 계산하는 Python 표준 라이브러리 예제다. 실제 Classiq, Intel Quantum SDK 또는 physical quantum hardware를 사용하지 않는다.

```python
from math import sqrt, isclose

a = 1 / sqrt(2)
# Ideal |00> and |11> amplitudes after H and CNOT.
state = [complex(a), 0j, 0j, complex(a)]
probs = [abs(x) ** 2 for x in state]
assert isclose(sum(probs), 1.0)
assert isclose(probs[0], 0.5)
assert isclose(probs[3], 0.5)
assert probs[1] == probs[2] == 0
print(probs)
```

이 예제는 ideal amplitude를 직접 지정한 산술이며 gate engine 구현이나 hardware validation이 아니다. 양자 컴파일러 equivalence는 small circuit의 independent simulation, classical postprocessing 및 resource check가 필요하다.

## 8. Full-stack qualification matrix (18개)

| ID | 검증 | evidence |
|---|---|---|
| Q01 | high-level algorithm semantics | independent reference |
| Q02 | synthesis reproducibility | tool version and artifact |
| Q03 | logical circuit equivalence | ideal oracle |
| Q04 | hardware mapping | native gate/topology contract |
| Q05 | resource estimate | qubits, count, depth definitions |
| Q06 | compiler regression | versioned test circuits |
| Q07 | calibration stability | timestamp and drift |
| Q08 | device uniformity | sample and lot distribution |
| Q09 | coherence | defined measurement protocol |
| Q10 | single-qubit gates | metric and CI |
| Q11 | two-qubit gates | distinct fidelity evidence |
| Q12 | readout | confusion matrix |
| Q13 | concurrent operations | cross-interference evidence |
| Q14 | cryogenic integration | approved heat/control measurements |
| Q15 | repeated circuits | shot counts and distribution |
| Q16 | logical error correction | encoded logical evidence |
| Q17 | application outcome | validated classical comparison |
| Q18 | release maturity | model gaps, actual hardware status |

PROPOSED. 실제 qubit, cryogenic setup, compiler 및 quantum SDK에서 실행하지 않았다. 인수의 전략적 가치와 실제 기술 통합 성과는 closing 이후의 구체적인 제품·연구 및 독립 재현 결과로 평가해야 한다.

## 출처 (2026-12-28)
- [Q1 Intel Classiq acquisition announcement, 2026-10-26](https://www.intel.com/content/www/us/en/newsroom/news/corporate/intel-classiq-accelerate-scalable-quantum-computing.html)
- [Q2 Intel Q3 2026 SEC filing](https://www.sec.gov/Archives/edgar/data/50863/000005086326000191/intc-20260926.htm)
- [Q3 Intel quantum computing systems research](https://www.intel.com/content/www/us/en/research/quantum-computing.html)
- [Q4 Control-Noise Trade-offs in Industrially Integrated Si/SiGe Spin-1/2 Qubits, arXiv:2610.41890](https://arxiv.org/abs/2610.41890) — 2026-10-30 preprint; 연구의 device-specific 결과.
- [기존 Intel Loihi / Tunnel Falls 보고서](인텔AI소프트웨어펌웨어미래연산_intel-software-research-20261228.md)

공개된 연구 결과, 계획된 인수, 일반 물리 모델과 향후 검증 계획을 구분한다. 미확인 내부 성능과 실제 상용화 시기를 추측하지 않는다.
