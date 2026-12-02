# 디지털 회로와 칩 설계 | Digital Circuits and Chip Design

[학습 목차](../README.md)

디지털 칩은 전압 범위를 0과 1로 해석하고, 논리 회로로 값을 계산한 뒤, 클록에 맞춰 그 결과를 저장합니다. 실리콘 검증에서 간헐적으로 값이 달라질 때는 논리식, 데이터가 도착한 시간, 리셋·전원 상태를 각각 확인합니다. 칩이 어떤 설계 절차를 거쳤는지 알면 물리적인 이상과 사양 해석 문제를 구분하는 데 도움이 됩니다.

## 트랜지스터에서 상태를 저장하는 회로까지

CMOS 인버터에는 pMOS와 nMOS를 씁니다. 입력이 낮으면 pMOS가 출력 노드를 전원 쪽으로 연결하고, 입력이 높으면 nMOS가 접지 쪽으로 연결합니다. 이를 이상적인 디지털 값으로 해석하면 입력의 반대 값이 나옵니다. 실제로는 배선과 게이트에 있는 전하를 옮기는 데 시간이 걸리며, 전원 전압과 부하에 따라 출력의 전환 시간이 달라집니다. [MIT 6.004 CMOS 기술](https://ocw.mit.edu/courses/6-004-computation-structures-spring-2009/resources/lecture-notes/) · [MIT 6.004 순차 논리와 동기화](https://ocw.mit.edu/courses/6-004-computation-structures-spring-2017/pages/c6/c6s1/)

| 개념 | 동작 | 작은 예 |
| --- | --- | --- |
| 조합 논리 | 현재 입력을 계산해 출력을 만듭니다. 입력 변화가 출력에 도착하기까지 전파 지연이 있습니다. | AND, 덧셈기, 입력 중 하나를 고르는 멀티플렉서 |
| 래치와 플립플롭 | 래치는 열려 있는 구간에 입력을 따를 수 있습니다. 에지 트리거 플립플롭은 정해진 클록 에지에서 입력을 저장합니다. | 8비트 레지스터는 8개의 저장 비트를 가집니다. |
| 상태 기계 | 지금의 상태와 입력으로 다음 상태와 출력을 결정합니다. | 유휴 → 요청 → 대기 → 완료 |
| 카운터 | 저장된 값에 다음 값을 계산해 일정 이벤트마다 다시 저장합니다. | 2비트 카운터는 매 클록 증가한다면 `00 → 01 → 10 → 11 → 00`으로 반복합니다. |

예를 들어 요청이 수락될 때만 증가하는 카운터라면 클록 수와 실제 전송 수가 다릅니다. 전송을 표시하는 두 신호가 함께 1인 순간에만 증가하도록 상태 전이를 정의할 수 있습니다. 시뮬레이션에서 각 클록의 기대값을 작성한 뒤 실리콘의 카운터 변화량과 비교하면, 단순히 총합이 다른 경우보다 첫 차이가 난 조건을 찾기 쉽습니다.

```mermaid
flowchart LR
  S["현재 상태 레지스터"]
  C["다음 상태를 계산하는 조합 논리"]
  E["전송 수락·리셋 등 입력"]
  S --> C
  E --> C
  C -->|"클록에서 저장할 값"| S
```

## 타이밍과 클록 도메인

플립플롭은 클록 에지 전후의 일정 시간 동안 입력이 안정돼 있어야 합니다. 에지 앞의 조건이 setup, 에지 뒤의 조건이 hold입니다. STA(정적 타이밍 분석)는 클록과 제약, 셀 지연, 배선의 기생 성분을 바탕으로 경로 지연과 허용 시간의 차이인 slack을 계산합니다. 계산은 입력한 공정·전압·온도와 모드에 대해 성립하며, 잘못된 제약이나 빠진 경로는 별도로 확인해야 합니다. [MIT 6.004 동기 논리 타이밍](https://ocw.mit.edu/courses/6-004-computation-structures-spring-2017/pages/c6/c6s1/) · [OpenSTA 공식 저장소](https://github.com/parallaxsw/OpenSTA)

클록 스큐와 불확실성을 빼고 보는 같은 클록의 예입니다. 출발 플립플롭의 최대 clock-to-Q가 0.20 ns, 조합 경로의 최대 지연이 1.10 ns, 도착 플립플롭의 setup 요구 시간이 0.15 ns라면 한 주기에 최소 1.45 ns가 필요합니다. 1.60 ns 주기에서는 setup slack이 0.15 ns입니다. 반대로 최소 clock-to-Q 0.08 ns와 최소 경로 지연 0.06 ns를 더한 0.14 ns가 hold 요구 시간 0.10 ns보다 길어서 hold slack은 0.04 ns입니다. 주기를 1.40 ns로 줄이면 간소화한 계산에서 setup은 0.05 ns 부족하고, 같은 에지를 비교하는 hold 여유는 그대로입니다. 실제 보고서에서는 각 경로의 스큐, 제약, 불확실성과 공정 조건까지 확인합니다.

| 경계를 건너는 값 | 흔히 쓰는 방법 | 확인할 조건 |
| --- | --- | --- |
| 천천히 바뀌는 1비트 레벨 | 도착 도메인의 연속 플립플롭으로 동기화합니다. | 충분한 해소 시간이 있는지, 신호가 도착 클록에서 관측될 만큼 유지되는지 봅니다. |
| 짧은 이벤트 또는 펄스 | 토글·확인 응답 방식이나 펄스 연장 등을 사용합니다. | 전송 속도 조건과 연속 이벤트의 유실·중복 여부를 확인합니다. |
| 여러 비트 데이터 | 계약으로 데이터 안정 시간을 보장하는 핸드셰이크나 비동기 FIFO를 사용합니다. | 같은 단어를 구성하는 비트가 함께 해석되는지, full·empty와 처리 순서가 맞는지 봅니다. |
| 리셋의 도메인 경계(RDC) | 설계에 맞춰 리셋 해제 시점과 서로 다른 리셋을 받는 블록 사이의 상태 전달을 관리합니다. | 한 블록이 초기화되는 동안 다른 블록이 어떤 신호를 읽는지와 복구 순서를 확인합니다. |

CDC(클록 도메인 교차)에서 비동기 입력이 플립플롭의 샘플링 에지 가까이 바뀌면 내부 회로가 잠시 명확한 0 또는 1로 안정되지 않는 준안정 상태가 생길 수 있습니다. 동기화기는 이 상태를 다음 단계에서 관찰할 확률을 낮춥니다. 짧은 펄스를 놓치거나 여러 비트를 서로 다른 시점에 읽는 문제는 별도의 전달 규약으로 다룹니다. 리셋 자체의 해제 타이밍과, 독립된 리셋을 쓰는 두 블록 사이에서 생기는 전달 문제도 살펴봅니다. [AMD UG949 비동기 클록과 CDC 검토](https://docs.amd.com/r/2021.1-English/ug949-vivado-design-methodology/Constraining-Asynchronous-Clock-Groups-and-Clock-Domain-Crossings) · [AMD UG949 리셋과 기동 동기화](https://docs.amd.com/r/en-US/ug949-vivado-design-methodology/Controlling-and-Synchronizing-Device-Startup)

## RTL에서 실제 칩까지

| 단계 | 산출물 | 검증에 주는 단서 |
| --- | --- | --- |
| 사양·RTL(Register Transfer Level) | 레지스터 지도, 상태 전이, 클록별 데이터 흐름 | 정상의 기준과 실패가 시작된 제어·데이터 조건을 확인합니다. |
| 시뮬레이션·형식 검증·에뮬레이션 | 파형, 속성 검사 결과, 긴 시나리오 기록 | 파형에서 신호나 상태가 기대값과 처음 다른 시점을 찾고, 속성 검사는 정한 가정 안에서 설계가 요구사항을 지키는지 살펴봅니다. |
| 논리 합성과 물리 설계 | 게이트 연결 목록, 플로어플랜, 배치, 클록 트리, 배선 결과 | 클록·물리 경로와 논리 블록 위치, 타이밍 보고서를 연결합니다. |
| 사인오프 | 타이밍, 물리 규칙, 연결 일치, 전원 무결성 등 검토 결과 | 제약·공정·패키지 조건을 살펴보고 실측 결과와의 차이를 해석합니다. |
| DFT(테스트를 고려한 설계) | 스캔 체인, ATPG 패턴, 메모리 자체 검사, 경계 스캔 등 | 패턴·주소·핀에서 나온 실패 위치를 기능 시험 결과와 연결합니다. |

DFT의 내부 스캔은 플립플롭에 시험 패턴을 넣고 회로가 응답한 값을 읽을 수 있게 합니다. ATPG는 특정 고장 모델을 드러낼 시험 패턴을 생성합니다. MBIST는 칩 안의 검사 회로로 내장 메모리 등을 시험합니다. 경계 스캔은 핀 근처의 관측·제어 셀을 이용해 회로 연결을 살펴볼 수 있습니다. 각 방법의 통과는 사용한 조건과 검출 범위를 나타냅니다. 제품의 장시간 동작, 전압과 온도가 바뀔 때의 한계, 복잡한 초기화 순서는 시스템 수준에서 함께 확인합니다. [OpenROAD RTL-to-GDS 흐름](https://openroad-flow-scripts.readthedocs.io/en/latest/tutorials/FlowTutorial.html) · [OpenROAD 스캔 삽입](https://openroad.readthedocs.io/en/latest/main/openroad/dft/README.html) · [Siemens Tessent 제조 검사](https://www.siemens.com/en-us/products/ic/tessent/test/) · [Siemens 경계 스캔](https://www.siemens.com/en-us/products/ic/tessent/test/boundaryscan/)

FPGA에서는 제조된 프로그래머블 로직과 배선을 비트스트림으로 구성하므로 디지털 기능을 반복해서 바꿔 볼 수 있습니다. ASIC은 공정에 맞춰 확정한 회로와 배선을 제작합니다. FPGA에서 재현한 기능 시험은 입력·출력 규약과 상태 전이를 검토하는 데 유용합니다. ASIC의 셀 지연·아날로그 IP·실제 패키지와 전원 조건은 대상 칩에 맞는 검증이 필요합니다. [AMD FPGA 구성 개요](https://docs.amd.com/r/en-US/ug570-ultrascale-configuration/Overview) · [OpenROAD RTL-to-GDS 흐름](https://openroad-flow-scripts.readthedocs.io/en/latest/tutorials/FlowTutorial.html)

물리 검증에서 DRC(Design Rule Check)는 폭·간격과 같은 제조 규칙을 확인하고, LVS(Layout Versus Schematic)는 배치에서 추출한 연결과 설계상 연결을 비교합니다. 배선의 저항과 정전용량 추출 결과는 타이밍·전원 분석 등의 입력이 됩니다. 각 검사를 통과했다는 정보는 해당 규칙과 조건의 결과입니다. 시제품이 전압·온도 조건에서 요구된 인터페이스 동작을 하는지는 칩에서 관찰합니다. [반도체 설계의 DRC·LVS·PEX](../../반도체설계_semiconductor-design/10-DRC와LVS및PEX_physical-verification.md)

## 연습 · 재시작 직후의 간헐적 누락

독립된 두 도메인 사이에서 알림을 전달하는 장치가 있습니다. 평상시에는 사건 100개를 모두 받았지만, 소프트 리셋 직후의 첫 이벤트가 100번 중 2번 누락됐다고 가정합니다.

1. 리셋 전에는 재현되지 않는지 확인하고, 출발 이벤트와 도착 이벤트에 같은 순번을 매깁니다.
2. 두 도메인의 리셋 해제와 첫 이벤트 발생을 각각 기록합니다. 출발에서 이벤트 자체가 없었는지, 나갔는데 수락되지 않았는지 구분합니다.
3. 첫 이벤트를 시작하는 시점을 달리하되 전압·클록·입력 데이터는 그대로 둡니다. 일정한 대기에서 실패 빈도가 바뀐다면 초기화 순서와 도메인 간 인계를 우선 조사합니다.
4. RTL 파형·CDC/RDC 검사·칩에서 얻은 기록을 맞대고, 수정한 뒤 리셋 반복과 정상 연속 전송을 함께 확인합니다. 재현 빈도는 조건별 표본 수와 같이 남깁니다.

이 사례의 수치는 학습용입니다. 타이밍 계산과 CDC 원리는 [설계와 검증 사례](../../설계와검증사례_engineering-cases/README.md)의 RTL·CDC 사례로 이어집니다.

## English summary

This chapter follows digital logic from CMOS gates and state registers to timing, clock and reset crossings, ASIC implementation, and design for test. A worked timing example and a hypothetical reset failure illustrate how to connect pre-silicon evidence with observations from a chip.
