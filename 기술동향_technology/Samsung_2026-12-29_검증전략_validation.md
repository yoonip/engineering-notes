# 삼성전자 반도체 및 AI 인프라의 검증 전략: 실리콘 bring-up에서 제품 승인까지

2026-12-29. [기술 동향 본문](Samsung_2026-12-29_기술리더십리뷰.md)의 후속 문서입니다. 공개 사양을 시스템 검증 요구사항으로 전환한 독립적인 제안이며 삼성전자 내부 테스트 계획이 아닙니다. 각 시험의 전압·온도·전류·기계적 한계는 실제 부품의 승인 사양과 장비 매뉴얼에 따릅니다. 숫자로 제시한 한계는 별도 표시한 교육용 예제이며 양산 기준이 아닙니다.

## 1. 요구사항과 증거

개발팀의 목표는 성공 시연이 아니라 가능한 운용 범위에서 기능과 성능이 유지된다는 증거를 제공하는 것입니다. 제품별 위험이 다르더라도 공통 구조는 같습니다.

```mermaid
flowchart TD
    A["Requirement / use case"] --> B["Risk and failure mode"]
    B --> C["Test case and instrumentation"]
    C --> D["Controlled configuration"]
    D --> E["Raw trace / measurement"]
    E --> F{"Meets agreed criterion?"}
    F -- No --> G["Hold / reproduce / isolate / fix"]
    G --> C
    F -- Yes --> H["Regression / review"]
    H --> I["Release or qualification gate"]
```

| Gate | 선행 조건 | 증거 | 미승인 조건 |
| --- | --- | --- | --- |
| G0 설계 준비 | spec, interface contract, errata 검토 | 버전 고정, test plan, coverage | 요구사항 출처 누락 |
| G1 초기 실리콘 | 승인 보드·전원·클럭 | rail, reset, boot trace | 과전류 또는 초기화 오류 |
| G2 기능 | 기본 boot/driver | reference 데이터와 비교 | mismatch, timeout |
| G3 특성 평가 | 기능 안정 | PVT 및 전력-성능 곡선 | 승인 영역의 마진 부족 |
| G4 상호운용 | 승인 host·firmware | 조합별 matrix, recovery 기록 | 호환성 오류, 데이터 유실 |
| G5 신뢰성 | 평가 구성 고정 | 스트레스와 회복, failure analysis | 재현 가능한 치명 오류 |
| G6 제품 승인 | 요구사항·waiver 정리 | 담당자 승인, regression 및 traceability | 미해결 치명 이슈 |

상위 gate 통과 여부는 하위 gate 기록을 대체하지 않습니다. 실패 샘플을 제외해서 평균을 높이면 실제 제품의 분포를 왜곡할 수 있습니다.

## 2. 공통 계측 구성

| 장비 또는 관측 경로 | 역할 | 주의할 측정 오차 |
| --- | --- | --- |
| Oscilloscope 및 differential probe | rail transient, clock, eye | 프로브 loading, 대역폭, de-embedding |
| BERT / PHY loopback | BER 및 lane margin | PRBS 종류, lock 상태, 실제 bit 수 |
| VNA/TDR | 채널 S-parameter, 반사 위치 | 기준면, fixture, calibration |
| Logic analyzer / trace | reset, interrupt, 디지털 이벤트 | sample rate, trace overflow |
| PMIC telemetry / 전력 분석기 | idle/active energy | rail 합산, 측정 주기, offset |
| 온도 센서 / thermal camera | hotspot, throttling | emissivity, 센서 위치, junction 추정 |
| JTAG / UART / boot log | 초기화, 예외, firmware 상태 | halt에 의한 타이밍 변화 |
| OS PMU / perf / ftrace | CPU, memory, scheduler | counter multiplexing, privilege, clock |
| ATE / wafer sort | 제조 분류, 전기적 특성 | correlation, tester repeatability |

시간 동기화가 없으면 전류 transient와 소프트웨어 오류의 선후 관계를 잘못 해석할 수 있습니다. 트리거 기준 이벤트, 공통 시간축, sample rate, capture 설정, 환경 조건을 raw evidence에 함께 보관합니다.

## 3. Exynos 2700: heterogeneous SoC bring-up

일반적인 ARM SoC의 흐름은 전원 안정 → reset 해제 → BootROM → 초기 firmware → DRAM training → bootloader → kernel → driver → workload입니다. 실제 Exynos의 firmware 구성이나 주소를 공개 확인 없이 지정하지 않습니다.

| ID | 목적 | 자극 | 관측·승인 기준의 형태 |
| --- | --- | --- | --- |
| EX-01 | cold boot | 정상 전원 사이클 | 단계별 boot checkpoint, reset reason |
| EX-02 | DRAM init | 승인 온도·전압·클럭 범위 | training status, pattern 무결성 |
| EX-03 | CPU coherency | 다중 코어 생산자/소비자 | checksum, ordering, timeout |
| EX-04 | DMA/IOMMU | 정상 매핑과 동시 부하 | 데이터 일치, completion 및 fault 분리 |
| EX-05 | DVFS | 부하 단계 전환 | rail과 clock 안정, 데이터 일치 |
| EX-06 | NPU | reference model 및 고정 입력 | 정확도, latency, energy/inference |
| EX-07 | GPU+NPU+CPU | 실제 mixed workload | sustained throughput 및 온도 |
| EX-08 | suspend/resume | 승인 저전력 상태 반복 | interrupt, device recovery, wake latency |
| EX-09 | watchdog | 문서화된 정상 recovery 시험 | reset reason, 복구 뒤 정상 기능 |
| EX-10 | thermal policy | 허용 범위 내 열 부하 | 정상 throttling, 지속 정확성 |

### 3.1 DMA 문제의 구분

CPU cache coherence와 DMA coherence는 서로 다른 조건입니다. 일반적인 드라이버는 DMA API가 정하는 CPU/device buffer ownership과 메모리 ordering을 따릅니다. barrier만 추가해도 비일관적인 cache 내용이 자동으로 동기화되는 것은 아닙니다.

```mermaid
flowchart LR
    CPU["CPU: fill buffer"] --> S["DMA API: transfer ownership"]
    S --> DEV["Device: DMA operation"]
    DEV --> IRQ["Completion / IRQ"]
    IRQ --> SYNC["DMA API: return ownership"]
    SYNC --> CHECK["CPU: compare reference"]
```

CRC mismatch를 발견하면 먼저 주소 및 길이, descriptor generation, completion과 buffer 재사용 여부를 대조합니다. 다음으로 cache maintenance 및 barrier, IOMMU mapping lifetime, burst/alignment, clock/reset 전환을 조사합니다. 오류 원인 확인 전에 동시에 여러 설정을 바꾸지 않습니다.

### 3.2 성능 측정

고정 모델, 동일 입력 및 정확도 기준, 동일 배터리/전원 모드와 초기 온도를 사용합니다. latency p50/p95/p99, energy/inference, peak memory footprint, CPU fallback 비율, 주파수 변화와 온도를 기록합니다. 모델 최초 로딩은 warm inference와 분리합니다. 성능 모드 차이와 열 제한을 기록하지 않은 서로 다른 제품의 최고점 비교는 승인 근거가 아닙니다.

## 4. HBM4/HBM4E: 스택, PHY, package, RAS

| ID | 범위 | 측정 또는 검사 | 실패 분리 |
| --- | --- | --- | --- |
| HB-01 | KGD | wafer sort 및 parametric screening | core/base die |
| HB-02 | TSV / bonding | continuity, resistance, defect map | 접합 및 공정 |
| HB-03 | initialization | 채널 training 및 retry 상태 | PHY, controller, clock |
| HB-04 | data integrity | address/data pattern, 비교 | bit, lane, channel, stack |
| HB-05 | bandwidth | read/write 및 mixed streams | controller vs DRAM |
| HB-06 | SI/PI | approved timing/voltage shmoo | timing vs voltage vs thermal |
| HB-07 | thermal | 안정 부하와 hotspot | die별 열 경로, cooling |
| HB-08 | RAS | 문서화된 오류 보고·복구 경로 | corrected/uncorrected 구분 |
| HB-09 | aging | 승인 가속 시험 및 재검증 | drift, 접합, 열화 |
| HB-10 | field | 재현 로그 및 샘플 분석 | lot, board, firmware 상관 |

Shmoo는 두 변수에 대한 PASS/FAIL 영역을 그림으로 표시한 것입니다. 다음은 합성 데이터이며 실제 HBM 결과가 아닙니다.

| Offset / speed | 저속 | 명목 | 고속 |
| --- | --- | --- | --- |
| +2 step | PASS | PASS | PASS |
| +1 step | PASS | PASS | FAIL |
| 0 step | PASS | PASS | FAIL |
| -1 step | PASS | FAIL | FAIL |

단일 PASS 점만으로 양산 마진을 추정하지 않습니다. 셀마다 반복 횟수, test bit 수, 온도 안정, 오류 정의, 장비 정밀도 및 fail 위치를 기록합니다. 실제 전압은 제조사 허용 범위를 따릅니다.

BER의 zero-error 관측에서 독립 Poisson 모델의 단측 95% upper bound는 -ln(0.05)/N ≈ 3/N입니다. 가상의 10 Gbps 연속 측정에서 300초 동안 3×10^12 bit를 전송했고 오류가 없다면 upper bound는 약 10^-12입니다. 이는 BER=0을 증명하지 않습니다. FEC 후와 전의 bit error 관측 위치, lane별 유효 데이터 시간과 burst error의 상관성도 명시해야 합니다. 실제 HBM 광폭 채널의 오류 모델에 무비판적으로 적용하지 않습니다.

## 5. SOCAMM2: 서버 memory platform

기준 자료는 [2026-12-22 삼성 인터뷰](https://news.samsungsemiconductor.com/global/ces-innovation-awards-2027-honoree-lpddr5x-socamm2-a-compact-ai-server-module-powered-by-low-power-mobile-memory/)입니다. 인터뷰에서 공개한 calibration, 저전력 I/O, 모듈화 방향을 검증 항목으로 변환합니다.

| ID | 검증 항목 | 관측 |
| --- | --- | --- |
| SO-01 | 정상 장착 및 접촉 | 승인 torque/flatness, contact 상태 |
| SO-02 | 채널 training | phase 및 margin 분포 |
| SO-03 | read/write mixed | 실효 GB/s 및 데이터 일치 |
| SO-04 | memory refresh | 온도별 retention, refresh 정책 |
| SO-05 | 모듈 교체 | 정상 재조립 후 training, 무결성 |
| SO-06 | 서버 지속 부하 | W, GB/s/W, hotspot |
| SO-07 | 부품/보드 variation | 제조 lot 및 host별 결과 |
| SO-08 | RAS | 문서화된 ECC/보고 경로 지원 여부 |
| SO-09 | 전력 상태 | idle, active, recovery |
| SO-10 | 시스템 수명 | 승인 기구 및 환경 신뢰성 절차 |

DDR5 RDIMM과 비교 시 용량, 총 채널, NUMA, workload, OS 정책을 동일하게 맞추거나 차이를 공개합니다. peak bandwidth / peak power를 실제 에너지 효율로 계산하지 않습니다. 일정한 작업량에서 전체 joule을 측정합니다. 검증용 dummy platform과 실제 고객 보드는 fixture 및 channel 특성이 다를 수 있으므로 상호 correlation이 필요합니다.

## 6. UFS 5.0: M-PHY 및 NAND end-to-end 검증

[MIPI 공개 자료](https://www.mipi.org/press-releases/mipi-releases-unipro-v3-and-mphy-v6-accelerating-jedec-ufs-performance-for-edge-ai-in-mobile-pc-automotive)와 [삼성 12/15 인터뷰](https://news.samsungsemiconductor.com/global/ces-innovation-awards-2027-honoree-ufs-5-0-the-industrys-first-next-generation-storage-solution-optimized-for-on-device-ai/)에 기반합니다.

| 계층 | 위험 | 검증 항목 |
| --- | --- | --- |
| M-PHY | PAM4 eye closure, jitter, ISI | 승인 PHY mask, EQ 및 margin |
| UniPro | CRC, FEC, lane alignment | 정상 링크 및 보고 counter |
| UFS protocol | startup, power transition | 호스트별 상태 전이 |
| Controller | queue 및 timeout | completion/timeout, ordering |
| FTL | mapping, wear, GC | steady-state write 및 복구 |
| NAND | read disturb, retention | 승인 qualification |
| Application | model loading, random latency | TTFT, p99, 정확성 |

PAM4의 한 symbol은 2 bit입니다. 46.694 Gbps가 정확한 bit rate라고 가정하면 symbol rate는 23.347 GBd, symbol UI는 약 42.83 ps입니다. line encoding과 link-layer overhead는 별도입니다. 3개의 eye 각각의 높이와 폭, BER 측정점, receiver adaptation 상태가 있어야 raw bit rate를 의미 있게 해석할 수 있습니다.

호스트별 호환성 시험은 AP 모델과 stepping, board revision, firmware, gear, lane count, power state, workload를 축으로 구성합니다. 양산 AP가 없는 시점에는 emulator, FPGA 기반 모델, protocol exerciser를 활용할 수 있지만 모델 통과가 실물 SI/PI 검증을 대체하지 않습니다.

실습용 Linux에서 이미 마운트된 안전한 테스트 디렉터리 안에 일반 파일을 생성할 때만 다음과 같은 fio workload를 사용할 수 있습니다. 실제 UFS 제품이나 성능 인증을 대체하지 않습니다. 여유 공간과 저장장치 수명 영향을 확인합니다.

```bash
# 테스트 전용 빈 디렉터리에서 실행합니다. raw device에는 실행하지 않습니다.
fio --name=sample --filename=./ufs-lab.bin --size=64M \
    --rw=randread --bs=4k --iodepth=1 --ioengine=psync \
    --direct=1 --runtime=10 --time_based --group_reporting
```

위 예제는 읽기 경로 관찰용입니다. 파일을 준비하는 과정에 쓰기가 필요할 수 있으며 파일시스템 캐시, ioengine 및 O_DIRECT 지원을 확인합니다. 실제 queue depth 비교에는 적절한 비동기 엔진을 선택합니다. 명령은 이 문서를 작성하면서 실제 실행하지 않았습니다.

## 7. 2nm GAA: characterization과 제조 피드백

PDK와 라이브러리는 구현의 시작이며 실제 실리콘으로 correlation해야 합니다.

| 구분 | 검증 질문 |
| --- | --- |
| Standard cell | PVT별 delay/leakage가 timing model과 맞습니까? |
| SRAM | read/write/hold Vmin과 repair 결과가 허용 범위에 있습니까? |
| Interconnect | extraction RC 및 실제 지연의 차이는 얼마입니까? |
| PDN | 동적 IR drop 및 EM lifetime margin이 충분합니까? |
| Clock | PLL lock, jitter 및 clock domain crossing이 안정적입니까? |
| Reliability | 승인 시험에서 BTI, HCI, TDDB, EM이 허용 범위입니까? |
| Manufacturing | defect map, lot 분포, tester correlation이 일관적입니까? |
| Package | warpage, 접합, 온도와 substrate 특성이 적합합니까? |

설계 수율과 제조 수율은 서로 독립적인 지표가 아닙니다. 예를 들어 SRAM의 낮은 전압 동작 실패는 공정 변동뿐 아니라 cell 설계, 주변 회로, 공급망 임피던스와 상관될 수 있습니다. 원인 모델을 검증하려면 wafer map, 전기적 특성, 테스트 조건, 동일 설계의 다이 분포를 함께 분석합니다.

## 8. vRAN, physical AI 및 냉각

통신망의 평균 throughput은 제어 시스템의 deadline 보장을 의미하지 않습니다. CPU affinity, NUMA locality, accelerator contention, 시간 동기, 패킷 큐 및 무선 환경을 고정해 baseline을 기록합니다.

| 항목 | 실험 | 관측 |
| --- | --- | --- |
| RAN scheduling | AI 부하 on/off | deadline miss, PRB 활용, CPU |
| RF 환경 | 승인된 lab channel model | BLER, throughput, retransmission |
| Edge inference | workload 변화 | p99.9 E2E latency |
| Recovery | 계획된 정상 failover | recovery time, state consistency |
| Thermal | chip/board/rack 지속 부하 | junction, coolant, W |
| Cooling | 승인 유량 및 장비 failover 시험 | thermal transient, alarm, redundancy |
| Facility | 동일 IT load 비교 | PUE, water 및 energy 경계 |

예를 들어 100,000개의 latency sample 중 50개가 20 ms deadline을 넘으면 관측 miss rate는 0.05%입니다. 그 값이 특정 서비스의 SLA에 적합한지는 제품의 요구사항과 독립 검증에 따라 결정합니다. 로봇의 독립적인 현장 안전 장치를 통신망 품질로 대체하지 않습니다.

## 9. 실패 기록 및 회귀

다음 JSON은 traceability를 위한 예제 schema입니다. 값은 예시이며 실제 검증 결과가 아닙니다.

```json
{
  "test_id": "EX-04",
  "run_id": "example-0001",
  "status": "NOT_RUN",
  "board_revision": null,
  "silicon_stepping": null,
  "firmware_sha256": null,
  "driver_commit": null,
  "instrument_calibration_id": null,
  "conditions": {"temperature_c": null, "voltage_v": null},
  "observations": {"bytes_checked": null, "mismatch_count": null},
  "criterion_ref": null,
  "raw_artifacts": [],
  "notes": "Template only; no physical measurement."
}
```

Root-cause review는 증상 → 가설 → 통제 실험 → 반증 가능성 → 원인 → 수정 → 동일 조건 재현 실패 방지 → 전체 regression 순서로 구성합니다. 설정 변경으로 증상이 사라져도 원인 규명이 완료되었다고 간주하지 않습니다. 이전 로그는 덮어쓰지 않고 sample 식별자와 구성 hash를 유지합니다.

## 10. 검증 리더의 우선순위

1. P0: 무결성, 전원·온도 안전, boot 및 recovery의 치명 오류를 먼저 닫습니다.
2. P1: 고객 운용 조건의 timing/voltage/thermal margin과 host interoperability를 확인합니다.
3. P2: 성능, 에너지, latency 분포 및 양산 분포를 개선합니다.
4. P3: 장시간 및 field 데이터를 제품 revision의 회귀 항목에 편입합니다.

이 순서는 본 문서에서 제안하는 위험 기반 예입니다. 모든 실제 승인 수치는 고객 계약, 제조사 규격, 제품 사용 조건 및 조직의 승인 책임자가 정해야 합니다. 삼성 제품의 회로, 실리콘 샘플, 내부 PDK나 원본 고객 실패 로그를 사용하지 않았으며 이 문서에 실제 시험 PASS 판정은 포함하지 않습니다.
