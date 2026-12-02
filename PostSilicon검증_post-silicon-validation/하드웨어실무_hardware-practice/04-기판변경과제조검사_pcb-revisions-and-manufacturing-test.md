# 기판 변경과 제조 검사 | PCB Revisions and Manufacturing Test

[Post-Silicon 검증 목차](../README.md) · [회로도와 데이터시트 읽기](01-회로도와데이터시트읽기_schematics-and-datasheets.md) · [패키지와 보드 고장 분석](../심화검증_advanced/44-패키지와보드고장분석_package-board-failure-analysis.md)

검증실에서 통과한 보드 하나를 바로 양산 라인의 기준으로 삼기는 어렵습니다. 생산품은 PCB 판본, 조립 옵션과 부품 로트, 검사 사이트에 따라 달라질 수 있습니다. 제조 검사는 어느 판본을 어떤 검사로 출하 판정했는지 다시 찾을 수 있게 설계합니다.

## 변경 내역을 만드는 단위

| 변경 | 따라가는 파일 | 먼저 다시 볼 조건 |
| --- | --- | --- |
| 풀업 저항, 전원 IC 또는 커넥터 변경 | 회로도, BOM, 승인 부품 목록 | 전기적 허용 범위, 정격뿐 아니라 전원 차단·부팅·부하 조건 |
| 배선층·비아·패드나 시험점 이동 | PCB, 적층·제조도, 드릴, 네트 정보 | 기준면·채널, 제조사 공차, 치구 핀의 위치·접촉 |
| 부품 방향·미실장 옵션 변경 | BOM, 조립도, 좌표·회전 파일, 검사 프로그램 | AOI 패턴, 부품의 핀 1, 기준 경계 |
| 펌웨어 구성 변경 | 빌드 ID, 초기 설정, 검사 스크립트 | 기판 판본별 이미지, 검사 모드 진입과 결과 전송 |
| 치구·측정 프로그램 변경 | 치구 개정, 프로그램·한계표, 사이트 ID | 재시험 일치, 사이트별 편차, 실패가 생기는 접촉점 |

기판 제작용 파일에는 레이어와 드릴, 적층 요구사항을 묶습니다. 조립용 파일에는 BOM, 부품 배치, 방향, 미실장 옵션을 함께 넣습니다. 검사 준비에는 어떤 넷이나 기능을 어떤 시험점·커넥터에서 확인하는지와 판정 프로그램이 필요합니다. 원점, 단위, 면, 회전을 CAD의 출력과 제조사 규칙에서 대조합니다. DRC는 지정한 간격·배선 규칙 등을 검사합니다. 결과를 실제 제작 공정의 허용치와 맞출 때 DFM(제조 가능성을 고려한 설계) 검토가 필요합니다. 시험점의 접근성, 치구 핀 문서, 현장에서 보이는 판정까지 검토하는 것은 보드 DFT(검사 가능성을 고려한 설계)입니다. [KiCad PCB Editor 9.0, 제작·조립 출력](https://docs.kicad.org/9.0/en/pcbnew/pcbnew.html) · [Ucamco Gerber 규격과 샘플](https://www.ucamco.com/en/gerber) · [Keysight In-Circuit Testplans, 보드 DFT와 치구](https://www.keysight.com/content/dam/keysight/en/doc/gate/application-notes/In-Circuit-Testplans.pdf#page=3)

```mermaid
flowchart LR
  D["회로도·PCB 변경 내역"] --> B["승인 BOM과 제조·조립 파일"]
  B --> S["시리얼·부품 로트·조립 판본"]
  S --> I["AOI·AXI·ICT·기능 검사"]
  I --> R["치구·사이트·프로그램 판본과 원시 결과"]
  R --> T["일차 판정·재시험·개선 확인"]
```

## 각 검사로 확인할 수 있는 범위

| 검사 | 관측 가능한 예 | 함께 필요한 확인 |
| --- | --- | --- |
| SPI(Solder Paste Inspection) | 부품을 올리기 전 인쇄한 솔더 페이스트의 양, 치우침, 높이 | 리플로우와 부품 탑재 이후의 접합 상태 |
| AOI(자동 광학 검사) | 카메라에서 보이는 누락·극성·조립 위치·일부 납땜 형상 | 부품 아래에 가려진 접합과 실제 전기 동작 |
| AXI(자동 X선 검사) | 설정한 영역에서 아래쪽 접합의 형상, 기공과 브리지 후보 | 모델·해상도·기준에 따른 오판과 전기적 영향 |
| ICT(인서킷 검사) | 치구 핀을 통해 단락·단선·부품값 등 접근 가능한 노드 | 회로에 병렬로 붙은 부품의 영향, 못 닿는 노드, 실제 구동 조건 |
| 경계 스캔 | 지원하는 IC와 네트에서 접근 가능한 핀 간 연결 | 아날로그 특성, 지원하지 않는 소자나 다중 상태 조건 |
| 기능 검사(FCT) | 보드를 켰을 때 부팅·인터페이스·데이터의 정한 동작 | 범위 밖 조합, 장시간·온도·부하의 검증 근거 |

같은 실패가 두 방법에서 보이면 각 방법에서 드러난 실제 현상을 따로 적습니다. 예를 들어 AXI가 가려진 접합에서 기공을 검출해도 그 자체가 부팅 불량과 같은 원인이라고 볼 수 없습니다. 반대로 기능 시험에서 바로 동작해도 대상 형상에 대한 제조 기준은 별도의 검사에서 판정합니다. [Omron 자동 검사 장비의 SPI·AOI·AXI](https://automation.omron.com/en/us/products/category/automated-inspection) · [Omron VT-X750 관측 항목](https://www.ia.omron.com/products/family/3683/specification.html) · [Keysight In-Circuit Testplans, 검사 유형](https://www.keysight.com/content/dam/keysight/en/doc/gate/application-notes/In-Circuit-Testplans.pdf#page=3)

## 교차 시험 예제 · 접촉 문제와 제품 불량 구별

가상의 두 사이트에서 같은 회로망의 ICT 단선 결과가 다르게 나왔습니다. 정상 대조 보드의 전기적 기준과 초기 상태는 별도로 기록했습니다.

| 보드 | 사이트 A 첫 시도 | 사이트 B 첫 시도 |
| --- | --- | --- |
| 기준 보드 G | 단선 판정 | 통과 |
| 검사품 U1 | 단선 판정 | 통과 |
| 검사품 U2 | 단선 판정 | 단선 판정 |

G와 U1의 결과는 사이트 A의 접촉 문제를 우선 조사할 근거입니다. 핀 위치와 압력 검출, 대상 보드 정렬 상태, 치구의 자체 검사 결과를 봅니다. U2는 두 사이트에서 실패했으므로 U1과 따로 관리하고 독립된 검사법으로 해당 경로를 확인합니다. 기준 보드 하나의 통과가 모든 한계값과 고장 검출을 입증하는 것은 아닙니다. 관리 절차에서는 정상 대조품과 함께 이미 원인이 확인된 실패 대조품, 장비 교정 상태, 다른 작업자와 사이트의 재현 결과도 대조합니다. [NIST, Gauge R&R 시험 설계와 재현성](https://www.itl.nist.gov/div898/handbook/mpc/section4/mpc4.htm)

별도의 가상 생산 기록에서 120개 중 115개가 첫 시도에 통과했다면 일차 통과율은 `115 ÷ 120 ≈ 95.83%`입니다. 승인된 절차로 초기 실패품 5개를 다시 검사해 4개가 통과한 최종 기록은 `119 ÷ 120 ≈ 99.17%`입니다. 두 수치와 함께 초기 실패 코드, 재시험한 이유, 최종 판정의 근거를 남겨야 검사 사이트의 반복적인 문제를 찾을 수 있습니다. 이 숫자는 한 로트 가정의 공정 기록이며 현장 고장률은 별도로 평가합니다.

교대 작업에 넘기는 기록에는 `보드·PCB·실장 판본 / 시리얼 / 제조 로트 / 검사 스테이션·치구 ID / 프로그램·한계표 판본 / 첫 결과 / 재시험·판정`을 포함합니다. [요구사항에서 출시 판정까지](../심화검증_advanced/45-요구사항에서출시판정까지_requirements-and-release-evidence.md)

## English summary

Keep fabrication, assembly and test revisions traceable. Combine optical, X-ray, electrical and functional checks according to their observability, and separate first-pass yield from recovery after retest.
