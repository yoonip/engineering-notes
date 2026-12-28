# Neuralink 차세대 실리콘: 3DIC·Chiplet·Low-power RTL·Physical Design·Signoff

**2026-12-28 KST | Silicon Engineering Lead 관점의 독립 공개자료 분석.** [통합 목차](README.md). 2026년 말 공식 채용 공고에서 확인할 수 있는 기술 방향과 일반 ASIC 설계 방법론을 정리한다. N1이 특정 선단 공정, 3DIC, ARM/RISC-V 또는 칩렛 구조를 채택했다고 주장하지 않는다.

## 1. 실제 공개 근거: 차세대 설계 역량

| 출처 | 확인되는 역량 | 확인되지 않는 것 |
|---|---|---|
| Digital Verification Engineer [A1] | 고처리량 저전력 DSP, SystemVerilog, coverage, UVM, formal, UPF, FPGA/emulation | 현재 RTL 및 검증 환경 |
| Physical Design and Verification Engineer [A2] | 선단 공정의 다중 다이 3DIC, 계층 설계, STA, IR/EM, 열·warpage 분석 | 실제 테이프아웃 시점·제품·공정 |
| Technical Project Lead [A3] | 설계부터 생산, 파운드리·EDA·IP·OSAT·ATE, silicon qualification | 실제 공급사와 내부 일정 |
| Embedded Software Engineer [A4] | bare-metal C/Rust, 저전력·무선·열·안전 요구 | 실제 MCU와 ISA·펌웨어 구조 |
| 공식 연구 목록 [A5] | 2021년 1024채널 신경 SoC 논문 | 2026년 내부 칩 구조 |

공고는 채용 수요 및 연구 방향에 관한 직접 자료다. 공고에 7/5/4/3 nm 경험이 등장한다고 특정 N1의 공정 노드를 추론하면 안 된다.

## 2. 2D·2.5D·3D 설계의 차이

```mermaid
flowchart TD
 A[시스템 기능 분할] --> B[단일 다이 2D]
 A --> C[2.5D: 패키지 내 병렬 다이]
 A --> D[3D: 수직 적층 다이]
 B --> E[설계 및 공정 집적]
 C --> F[다이 간 배선 및 인터포저]
 D --> G[수직 연결 및 다이 간 통합]
 E --> H[전력·성능·면적·검증]
 F --> H
 G --> H
```

| 구성 | 가능한 장점 | 주요 비용과 리스크 |
|---|---|---|
| Monolithic | 짧은 다이 내부 연결, 통합 단순화 | 다이 면적 및 공정 선택의 제약 |
| 2.5D chiplet | 서로 다른 기능 및 공정 활용 | 패키지 면적, 다이 간 연결, 검사 |
| 3DIC | 수직 집적과 높은 연결 밀도 | 발열, 열응력, 적층 수율, DFT |
| Heterogeneous integration | 아날로그·디지털·메모리 공정 최적화 가능 | 공정 간 호환성 및 공급망 |
| Board-level modular | 연구 중 기능 교체 용이 | 폼팩터, 연결 및 시스템 전력 |

BCI의 아날로그 기록 회로와 디지털 신호처리 로직은 서로 다른 공정 요구를 가질 수 있다. 고도 집적이 장점이더라도 전원·잡음·열·생체적합 패키지·검증 비용까지 고려해야 한다.

## 3. 3DIC 인터커넥트의 핵심 기술

| 기술 | 기능 | 검토 관점 |
|---|---|---|
| TSV | 실리콘을 관통하는 수직 연결 | 저항, 기생용량, 응력, 검사 |
| Microbump | 미세한 다이 간 연결 | 접합 균일성 및 장기 신뢰성 |
| Hybrid bonding | 절연체·도체 직접 접합의 계열 | 정렬·표면·결함 및 검사 |
| Interposer | 여러 다이의 고밀도 연결 기판 | 배선, 전력 분배, 제조 비용 |
| RDL | 패드 연결을 재배치하는 층 | 배선 저항, current density |
| Die-to-die interface | 다이 사이 논리 통신 경계 | 대역폭, 지연, 데이터 품질 |
| KGD | Known Good Die, 사전 검사한 다이 | 검사 커버리지와 잔존 결함 |
| Package co-design | 다이와 패키지 함께 최적화 | 전력, 열, 기계, 제조 |

실제 Neuralink의 다이 간 연결 기술, PHY, 적층 수 및 공정은 미확인이다.

### 수율 계산 예시

다이 3개가 각각 95% 양품이고 접합 후 양품률이 조건부로 98%라고 가정하면, 사전 선별하지 않은 단순 독립 모델의 전체 확률은 0.95³×0.98=84.02275%다. KGD 선별, 결함 상관관계, 재작업, 조립 단계를 제외한 가상 계산이다. 실제 제품 수율로 해석하지 않는다.

## 4. RTL에서 GDSII까지

```mermaid
flowchart LR
 A[Requirements / architecture] --> B[RTL 및 IP integration]
 B --> C[Functional verification]
 B --> D[Logic synthesis]
 D --> E[Floorplan 및 power plan]
 E --> F[Placement / CTS / routing]
 F --> G[Extraction / STA]
 G --> H[Physical verification / signoff]
 H --> I[Tape-out]
 C --> H
```

| 단계 | 입력 | 산출물 및 검토 |
|---|---|---|
| Architecture | 요구 및 워크로드 | 인터페이스, 성능·전력 예산 |
| RTL | 아키텍처 | 합성 가능한 로직, 명세 |
| Functional DV | RTL·명세 | testbench, assertion, coverage |
| Synthesis | RTL, 라이브러리, 제약 | gate netlist, equivalence |
| Floorplan | netlist, macro, package | 배치 공간과 전력 구조 |
| Placement | 셀·제약 | 물리 배치 |
| CTS | 클럭 제약 | clock tree, skew |
| Routing | 물리 배치 | 실제 배선 및 추출 |
| STA | netlist, parasitics, constraints | setup/hold 및 timing exception 검토 |
| Signoff | 최종 설계·모델 | DRC, LVS, IR/EM, timing, 열 등 |
| Tape-out | 승인된 데이터 | 제조 제출 및 revision |
| Bring-up | 실리콘, 보드, 펌웨어 | 실제 특성화 및 불일치 분석 |

## 5. STA와 MMMC

STA(Static Timing Analysis)는 기능 벡터를 모두 실행하지 않고 모델화된 타이밍 경로 및 제약을 분석한다.

- Setup: 데이터가 클럭 샘플링 이전의 요구 시간에 도착하는지 확인.
- Hold: 샘플링 이후 필요한 시간까지 데이터가 유지되는지 확인.
- OCV: 공정 변동으로 인한 지연 차이를 고려하는 모델 계열.
- MMMC: 여러 동작 모드 및 공정·전압·온도 코너에 걸친 검토.
- Timing exception: false path, multicycle path 등 일반 경로 모델의 예외. 실제 설계 의미와 근거를 확인.
- CDC/RDC: clock/reset 도메인 교차의 기능적 위험은 단순 STA로 해결되지 않음.

가상의 일반 ASIC 단일 주기 경로에서 required arrival 10 ns, actual arrival 8.7 ns이면 setup slack=1.3 ns다. actual arrival가 10.2 ns이면 −0.2 ns다. 실제 클럭 uncertainty, clock path, hold 분석은 포함하지 않았다. 특정 칩의 주파수나 마진이 아니다.

| 지표 | 의미 | 한계 |
|---|---|---|
| WNS | 최악의 음수 slack | 위반 경로의 전체 수를 나타내지 않음 |
| TNS | 음수 slack의 집계 | 경로 중복 및 도구 정의 확인 |
| Failing endpoints | 위반 endpoint 수 | 물리적 원인과 1:1 대응하지 않음 |
| Unconstrained paths | 제약되지 않은 경로 | 양의 slack만 보고 놓칠 수 있음 |
| Clock skew | 클럭 도착 차이 | 실제 jitter와 구분 |

## 6. 저전력 RTL과 UPF

일반 디지털 동적 전력 모델 P_dyn≈α C V² f는 스위칭 활동도 α, 유효 커패시턴스, 전압, 주파수와 연결된다. 누설전력, 아날로그 부하, 메모리, 전력 변환 손실은 별개다.

| 기술 | 주된 목적 | 검증 과제 |
|---|---|---|
| Clock gating | 불필요한 클럭 스위칭 억제 | 기능과 전이, clock enable |
| Power gating | 사용하지 않는 도메인 공급 차단 | 상태 및 도메인 전이 |
| Retention | 필요한 상태의 보존 | 저장과 복귀의 정의 |
| Isolation | 전원 상태가 다른 도메인 경계 | 유효 신호 경계 |
| Level shifting | 다른 전압 도메인 간 연결 | 전압 경계와 동작 |
| DVFS | 성능과 전력 상태의 조절 | 주파수·전압 상태별 검증 |
| UPF (IEEE 1801) | 전력 의도의 명세 | RTL·netlist·power-aware 검증 일관성 |

UPF가 존재한다고 전력이 최적화되거나 모든 전원 상태가 검증됐다는 뜻은 아니다. 실제 회사의 power domain, 순서, 보호 설정은 미확인이다.

```mermaid
flowchart LR
 A[기능 명세] --> B[RTL]
 C[전력 의도] --> D[UPF 모델]
 B --> E[Power-aware verification]
 D --> E
 B --> F[합성 및 물리 설계]
 D --> F
 E --> G[검증 근거]
 F --> H[물리 및 전력 signoff]
 G --> I[독립 설계 리뷰]
 H --> I
```

## 7. IR drop, EM, 열 및 기계적 응력

| 현상 | 개념 | 서로 연결되는 이유 |
|---|---|---|
| IR drop | 전력 배선의 전압 강하 | 회로 타이밍·잡음 특성에 영향 |
| Dynamic droop | 순간 부하에 따른 전압 변화 | 전력 모드 전이와 연결 |
| EM | 전류에 따른 장기 배선 열화 | 전류밀도와 온도 의존 |
| Thermal hotspot | 국소 열 집중 | 적층과 전력밀도에 영향 |
| Warpage | 패키지의 변형 | 접합과 배선 신뢰성에 영향 |
| CTE mismatch | 재료 열팽창 차이 | 온도 변화에 따른 응력 |
| Signal integrity | 신호 전달 특성 | 기생성분과 전원 환경 |

가상의 일반 전력망에서 0.1 A의 전류와 0.2 Ω의 경로 저항을 가정하면 IR drop은 20 mV다. 전체 시스템의 동적 전압·유도성 영향은 생략했다. N1의 허용 전압이나 배선 설계값이 아니다.

```mermaid
flowchart TD
 A[칩 및 패키지 워크로드] --> B[전력 분포]
 B --> C[IR drop 및 EM]
 B --> D[열 분포]
 D --> E[재료와 응력]
 C --> F[타이밍 및 신호 특성]
 D --> F
 E --> G[접합 및 신뢰성]
 F --> H[시스템 signoff 근거]
 G --> H
```

## 8. Pre-silicon DV에서의 검증 책임

| 방법 | 검증 범위 | 주된 한계 |
|---|---|---|
| UVM | 구조화된 constrained-random 검증 | coverage model 및 reference의 품질 |
| SVA | 시간적·논리적 속성 | property 및 환경 가정의 완전성 |
| Formal | 모델 내 속성 증명·반례 | 상태공간 및 추상화 |
| Code coverage | 실행된 코드 구조 | 명세 기능의 충분한 확인과 다름 |
| Functional coverage | 정의한 기능 및 조합 | 누락된 coverpoint |
| Emulation / FPGA | 장시간 시스템 및 SW 동작 | 아날로그 및 실제 PVT 재현 제한 |
| Gate-level simulation | netlist의 시간·전력 모델 | 모델·벡터 및 실행 비용 |
| Equivalence | 두 설계 표현의 기능 관계 | 지정한 환경과 추상화 전제 |

Simulation에서 통과하더라도 실제 실리콘의 AFE 잡음, 전력·온도·패키지 문제는 별도 특성화가 필요하다. 실리콘 bring-up은 검증을 대체하지 않고 다른 증거를 제공한다.

## 9. 리드 엔지니어의 signoff 체크리스트

| ID | 영역 | 확인할 산출물 |
|---|---|---|
| A01 | 요구와 명세 | 추적 가능한 requirement ID |
| A02 | RTL 검토 | revision, lint |
| A03 | 기능 검증 | regression 및 실패 기록 |
| A04 | Formal | property·가정·결과 |
| A05 | Coverage | code/functional 분리 |
| A06 | CDC/RDC | 구조와 waiver 근거 |
| A07 | UPF | 전원 상태 정의 |
| A08 | Power-aware DV | 전이와 유효성 |
| A09 | Equivalence | RTL/netlist 비교 |
| A10 | Synthesis | 제약과 리포트 |
| A11 | Floorplan | macro/pin/power 계획 |
| A12 | MMMC | 모드·코너 coverage |
| A13 | STA | setup/hold 및 미제약 경로 |
| A14 | Extraction | 기생 모델과 버전 |
| A15 | DRC/LVS | 최종 layout 검증 |
| A16 | IR drop | 부하 및 조건 |
| A17 | EM | 전류 및 수명 모델 |
| A18 | 3D 열 분석 | die/package 경계 조건 |
| A19 | 기계적 분석 | 열응력 및 변형 근거 |
| A20 | DFT/ATE | 검사 범위 및 잔존 결함 |
| A21 | 다이 및 패키지 수율 | 조건부 분모 |
| A22 | Bring-up | 실제 칩 revision 및 로그 |
| A23 | Qualification | 장기 성능 및 품질 |
| A24 | Release | 독립 검토와 변경 승인 |

## 10. 툴 체계

공개 Physical Design 공고 [A2]의 EDA 경험 예시는 Cadence Innovus/Genus/Tempus/Voltus, Synopsys ICC2/Fusion Compiler/PrimeTime/StarRC, Siemens Calibre 등이다. 다중 물리 분석 경험에는 Ansys 및 3DIC 관련 상용 도구가 포함된다. 회사 내부 라이선스, 실제 프로젝트 흐름, 버전을 의미하지 않는다.

교육용 오픈 도구로 Yosys(합성), Verilator(RTL simulation), OpenROAD(물리 설계 연구), SymbiYosys(formal workflow) 등이 있다. 실제 Neuralink IP 또는 공정을 구현할 수 있다는 의미는 아니며 이 문서에서 해당 도구를 설치하거나 실행하지 않았다.

## 11. 출처

- [A1] [Neuralink Digital Verification Engineer](https://job-boards.greenhouse.io/neuralink/jobs/7823342003).
- [A2] [Physical Design and Verification Engineer](https://job-boards.greenhouse.io/neuralink/jobs/8197036003).
- [A3] [Technical Project Lead, Silicon Engineering](https://job-boards.greenhouse.io/neuralink/jobs/8215682003).
- [A4] [Embedded Software Engineer, Implant Embedded Systems](https://job-boards.greenhouse.io/neuralink/jobs/6550259003).
- [A5] [Neuralink research publications](https://neuralink.com/updates/research/).
- [A6] [Neuralink 2021 SoC study](https://doi.org/10.23919/VLSICircuits52068.2021.9492480).

차세대 3DIC 역량을 공개 공고에서 확인했지만 제품의 구성·공정 노드·다이 수·공급사·테이프아웃 상태는 미확인이다. 예시 수치는 일반 ASIC의 교육용 계산이다.
