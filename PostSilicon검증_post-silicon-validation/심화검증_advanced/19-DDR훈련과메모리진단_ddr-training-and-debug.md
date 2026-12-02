# DDR 훈련과 메모리 진단 | DDR Training and Memory Debug

[Post-Silicon 검증 목차](../README.md) · [메모리 계층과 주소](../기초와실무_core/03-메모리계층과주소_memory-systems.md) · [첫 실리콘과 계측](../기초와실무_core/07-첫실리콘과계측_first-silicon-and-instrumentation.md)

DDR이 초기화됐다는 부팅 로그는 해당 초기화 절차가 완료됐다는 증거입니다. 장시간 읽기·쓰기가 정확한지, 리프레시가 처리되는지, 모든 온도 조건에서 오류가 없는지는 각각 시험합니다. 실패를 처음 볼 때는 훈련 단계, 주소·데이터 경로, 런타임 오류 보고를 나눠 기록합니다.

## 명령, 스트로브, 데이터가 지나가는 경로

```mermaid
flowchart LR
  A["CPU 또는 DMA 요청"] --> B["메모리 컨트롤러<br/>주소 매핑·큐·명령 스케줄"]
  B --> C["DDR PHY<br/>클록·스트로브·샘플링"]
  C -->|"CK·명령·주소"| D["DRAM<br/>채널·랭크·뱅크·행"]
  C <-->|"DQ·DQS"| D
```

메모리 컨트롤러는 요청 주소를 채널·랭크·뱅크·행·열로 해석하고, 데이터와 명령을 보낼 시점을 고릅니다. `ACT`는 뱅크의 행을 열고 `RD`와 `WR`은 열린 행에서 열을 지정해 데이터를 읽거나 씁니다. 같은 뱅크의 다른 행을 열려면 보통 `PRE`로 기존 행을 닫은 뒤 새 행을 엽니다. `REF`는 셀의 전하를 유지하기 위한 리프레시 명령입니다. 리프레시의 범위나 뱅크 선택은 DRAM 세대와 구성에 따라 달라집니다. 같은 주소라도 요청 큐, 열린 행, 리프레시 시점에 따라 완료 시간이 달라질 수 있습니다. [AMD PG150 v1.4, 메모리 컨트롤러](https://docs.amd.com/r/en-US/mig/Memory-Controller?contentId=dONBGnMoTbb1ac6wFTwk5Q) · [Micron DDR5 SDRAM New Features, Same-Bank Refresh](https://assets.micron.com/adobe/assets/urn%3Aaaid%3Aaem%3A5ea148c8-e3fe-489e-8489-99b1b9cdcd3c/renditions/original/as/ddr5-new-features-white-paper.pdf)

| 위치 | 뜻 | 처음 남길 정보 |
| --- | --- | --- |
| 채널·서브채널 | 컨트롤러가 명령과 데이터를 주고받는 경로입니다. 세대와 모듈에 따라 내부 구성이 다릅니다. | 컨트롤러·채널 ID, 모듈 위치, 실제 전송률 |
| 랭크 | 같은 칩 선택으로 동작하는 DRAM 묶음입니다. | 실패한 랭크와 다른 랭크의 동일 시험 결과 |
| 뱅크·행·열 | DRAM 내부의 저장 배열을 지정합니다. | 펌웨어가 보고한 주소, 주소 디코딩 자료의 판본 |
| 데이터 레인 | 하나의 스트로브 `DQS`와 연결된 데이터 신호 `DQ` 그룹입니다. x4와 x8처럼 그룹 폭이 다른 구성도 있습니다. | 읽기·쓰기 방향, 바이트·니블·비트 번호, 기판의 실제 핀 연결 |

호스트의 가상 주소, 컨트롤러가 해석하는 물리 주소, PHY가 내보내는 레인 번호는 서로 다른 식별자입니다. 여러 바이트 위치에 실패가 보여도 채널·랭크·뱅크를 알아내려면 주소 인터리브와 해시를 포함한 플랫폼의 매핑 정보가 필요합니다. 같은 레인 번호가 다른 랭크에서도 가리키는 물리 연결은 모듈과 기판의 매핑에서 확인합니다. [Linux EDAC의 채널·랭크·장치 폭 정의](https://docs.kernel.org/driver-api/edac.html) · [AMD PG353, 초기화와 훈련 단계](https://docs.amd.com/r/en-US/ddr4_pl/Memory-Initialization-and-Calibration-Sequence?contentId=9q2HU4crQjIl4Dv~b~Xl7w)

## 콜드 부팅에서 시작하는 훈련

PHY는 들어오는 데이터 신호를 유효 시간 안에서 샘플링해야 합니다. 기판을 따라가는 배선 길이, DRAM 위치, 전압과 온도에 따라 신호가 도착하는 시점이 달라집니다. 훈련은 알려진 패턴을 읽거나 써 보고 지연 및 판정 기준을 조정하는 과정입니다. AMD PG353의 DDR4 IP는 PHY 준비와 DRAM 초기화 뒤 `DQS Gate`, Write Leveling, 데이터 비트별 지연 및 중심 조정, 읽기·쓰기 기준 전압 훈련을 수행합니다. 이 순서는 해당 IP의 예입니다. DDR5의 명령·주소 또는 칩 선택 훈련처럼 세대와 컨트롤러가 추가하는 단계도 있습니다. [AMD PG353 v1.0, 초기화와 훈련 표](https://docs.amd.com/r/en-US/ddr4_pl/Memory-Initialization-and-Calibration-Sequence?contentId=9q2HU4crQjIl4Dv~b~Xl7w) · [Micron DDR5 SDRAM: More Than a Generational Update, Training](https://assets.micron.com/adobe/assets/urn%3Aaaid%3Aaem%3Af1706cdb-4b55-4568-84bc-b7ee42f46236/renditions/original/as/ddr5-more-than-a-generational-update-wp.pdf#page=4)

| 단계의 예 | 맞추는 것 | 실패 시 먼저 비교할 자료 |
| --- | --- | --- |
| 초기화 | 전원과 클록, 리셋, 모드와 임피던스 설정 등 메모리가 명령을 받을 조건을 준비합니다. | 리셋 해제와 기준 클록, 구성한 메모리 종류·토폴로지, 첫 오류 상태 |
| DQS Gate | 읽기에서 DRAM이 스트로브를 보내기 시작하는 구간을 찾아 수신 회로를 엽니다. | 읽기 프리앰블과 예상 지연, 마지막 통과 랭크, 게이트 여유 |
| Write Leveling | 쓰기 스트로브가 DRAM에 도달한 클록과 정렬되도록 조정합니다. | 랭크·레인별 결과, 실패 레인의 DQS 관련 신호 |
| DQ 지연 조정·샘플링 중심 찾기 | 같은 레인의 비트 도착 시점 차이를 맞추고 유효 구간 안에 샘플링 위치를 둡니다. | 비트별 왼쪽·오른쪽 경계, 특정 비트와 레인 전체의 차이 |
| 읽기·쓰기 Vref 훈련 | 수신기가 논리값을 나누는 기준 전압 또는 코드를 조정합니다. | 어느 방향의 수신기 값인지, 기준 전압과 시간 여유의 변화 |
| 훈련 후 기능 확인 | 정상 주소에 쓴 데이터가 예상대로 돌아오는지 확인합니다. | 최초 불일치 주소, 길이, 기대값과 실제값, 읽기·쓰기 부하와 오류 집계 |

[AMD PG353, DQS Gate](https://docs.amd.com/r/en-US/ddr4_pl/DQS-Gate?contentId=uxKcvX9QNmEm4iXMcmlpIg) · [AMD PG353, 읽기 비트 정렬](https://docs.amd.com/r/en-US/pg353-versal-acap-soft-ddr4-mem-ip/Read-Leveling-Calibration-Overview) · [AMD PG353, 읽기·쓰기 Vref 훈련](https://docs.amd.com/r/en-US/ddr4_pl/Read-and-Write-VREF-Calibration?contentId=cn8SJl4IH5ES93fVD8TFmg)

콜드 부팅과 소프트웨어 재시작의 조건을 기록합니다. 콜드 부팅에서도 전원 인가 전의 온도와 대기 시간이 매번 같은지 확인합니다. 플랫폼은 부팅 모드에 따라 일부 상태를 유지하거나 훈련을 다시 실행할 수 있으므로 빠른 부팅 성공만으로 전원 차단 후의 재현 조건을 판단하기 어렵습니다. 메모리가 준비되기 전에 멈춘 경우에는 운영체제 카운터 대신 제조사 펌웨어가 제공하는 단계 코드, 이미 동작하는 초기 로그, 보드의 클록·리셋 관측을 사용합니다.

## 가상 훈련 결과에서 시간 여유 읽기

아래는 한 DDR 수신 레인의 교육용 데이터입니다. 지연 탭 간격을 5 ps로 가정하고 Vref는 해당 수신기의 기준값에서 변화한 상대값으로 표시했습니다. 첫 통과 탭과 끝 통과 탭 사이가 끊김 없이 통과했을 때만 폭을 계산합니다.

| Vref 변화 | 첫 통과 탭 | 끝 통과 탭 | 관측 구간의 폭 |
| --- | --- | --- | --- |
| −20 mV | 12 | 20 | 40 ps |
| 0 mV | 10 | 28 | 90 ps |
| +20 mV | 16 | 24 | 40 ps |

0 mV 행의 중점은 `(10 + 28) ÷ 2 = 19`탭입니다. 19탭에서 관측한 양쪽 통과점까지는 각각 `9 × 5 ps = 45 ps`입니다. 같은 행에 통과한 탭은 총 19개지만 시작과 끝 사이의 간격은 18개입니다. 따라서 이 표의 폭은 90 ps입니다. 실제 눈의 경계는 탭 사이에 있을 수 있고 반복 횟수와 패턴에 따라 결과가 달라집니다. 실제 PHY의 탭 단위, 기준 전압 코드, 최소 눈 너비는 장비 문서를 확인합니다. [AMD PG353, Vref를 바꿔 시간 창을 비교하는 예](https://docs.amd.com/r/en-US/ddr4_pl/Read-and-Write-VREF-Calibration?contentId=cn8SJl4IH5ES93fVD8TFmg)

같은 채널의 전체 통과를 평가한다면 레인별 개별 최적값과 전체 경로가 동시에 만족하는 설정 범위를 구분합니다. 예를 들어 두 레인의 창이 `10~28`과 `18~24`이고 두 레인에 같은 탭을 적용해야 한다면 겹치는 범위는 `18~24`입니다. 지연선을 레인별로 설정할 수 있다면 각 레인의 선택점과 남은 여유를 따로 기록합니다.

## 오류가 모듈을 따라가는지 확인하기

아래 숫자는 진단 순서를 익히기 위한 가상 결과입니다. 각 행은 같은 부팅 이미지, 같은 목표 속도, 같은 온도에서 콜드 부팅을 20회 반복했습니다. 모듈 X와 Y는 해당 보드가 지원하는 동일 구성의 부품입니다.

| 시험 | 실패 횟수 | 처음 멈춘 위치 |
| --- | --- | --- |
| 보드 A·채널 0·모듈 X | 8/20 | 랭크 1, 레인 2의 읽기 정렬 |
| 보드 A·채널 0·모듈 Y | 7/20 | 랭크 1, 레인 2의 읽기 정렬 |
| 보드 B·채널 0·모듈 X | 0/20 | 모두 훈련 통과 |
| 보드 A·채널 0·모듈 X, 한 단계 낮은 지원 속도 | 0/20 | 모두 훈련 통과 |

지정 속도에서 A의 같은 경로에 실패가 남고, X를 B로 옮겨서는 관측되지 않았습니다. 기판 배선·소켓·PHY·펌웨어의 채널별 설정을 우선 조사할 단서입니다. 이 표만으로 특정 부품을 원인으로 확정할 수는 없습니다. A와 B의 보드 리비전, 모듈 삽입 상태, 전원, 훈련 코드와 온도 병행 기록을 확인합니다. 한 단계 낮은 속도에서 통과한 결과는 실패 경계에 대한 정보입니다. 요구된 속도에서의 통과 여부는 별도로 판정합니다.

## 훈련을 통과한 뒤의 오류 기록

| 관측 | 무엇을 말할 수 있는가 | 다음 비교 |
| --- | --- | --- |
| 시스템 ECC의 정정 가능 오류(CE)가 늘어납니다. | OS가 보고받은 오류 이벤트가 증가했습니다. | 같은 시간 구간의 변화량, 위치·주소·모듈 표기, 백그라운드 스크럽과 시험 부하 |
| 정정 불가 오류(UE)가 기록되거나 장비가 재시작됩니다. | 기록 가능한 범위에서 정정 실패 또는 시스템 재시작을 관측했습니다. | 재시작 전후의 오류·전원 기록, 독립 로그와 부트 ID |
| 온다이 ECC의 내부 정정이 동작합니다. | DRAM 칩 내부에서 보호하는 범위에 관한 증거입니다. | 시스템 ECC 보호 범위와 OS 오류 보고 경로를 따로 확인합니다. |
| 내장 메모리 자체 시험(MBIST)이 통과합니다. | 해당 메모리 매크로와 패턴, 주소 순회, 적용 조건에서의 결과입니다. | 시험 대상 메모리와 외부 DDR까지 이어지는 실제 전송 경로를 확인합니다. |

Linux에서는 지원되는 메모리 컨트롤러의 `ce_count`, `ue_count`와 DIMM별 `dimm_ce_count`, `dimm_ue_count`를 볼 수 있습니다. 예를 들어 30분 시험의 시작에 12, 끝에 17이었다면 같은 부팅과 같은 카운터 수명에서 관측한 CE 증가량은 5건입니다. 재부팅, 드라이버 재초기화, 카운터 리셋이 있으면 구간을 나눕니다. OS에 공개되지 않는 카운터는 미확인으로 기록합니다. 일반적인 DDR5 온다이 ECC의 내부 정정은 컨트롤러와 메모리 사이의 신호 경로 전체를 보호하는 시스템 ECC와 범위가 다릅니다. MBIST의 시험 범위도 구현과 연결에 따라 달라집니다. [Linux RAS 6.18, EDAC 카운터](https://docs.kernel.org/6.18/admin-guide/RAS/main.html) · [Micron DDR5 New Features, On-Die ECC](https://assets.micron.com/adobe/assets/urn%3Aaaid%3Aaem%3A5ea148c8-e3fe-489e-8489-99b1b9cdcd3c/renditions/original/as/ddr5-new-features-white-paper.pdf) · [Siemens Tessent MemoryBIST, 온칩 메모리 검사와 외부 메모리 지원](https://static.sw.cdn.siemens.com/siemens-disw-assets/public/81225/en-US/Siemens-SW-Embedded-memory-self-test-repair-and-debug-Tessent-MemoryBIST-FS-81225-C1#page=2)

## 확인 문제

한 DIMM에서만 오류가 보여 슬롯을 옮겼더니 CE도 따라갔다고 가정합니다. 그 결과를 반복해 물리 모듈과 오류의 관련성을 확인하되, 채널별 주소 매핑과 집계가 동일했는지 먼저 확인합니다. 반대로 여러 DIMM에서 같은 슬롯·레인에 오류가 남으면 해당 신호 경로를 먼저 조사합니다. 같은 주소만 반복해서 틀리는지, 부하가 높을 때 여러 주소에서 특정 비트가 틀리는지 비교하면 다음 시험을 고르는 데 도움이 됩니다.

## English summary

This chapter connects DRAM command scheduling with PHY training, read/write eye margins, and runtime ECC reporting. Worked examples read a synthetic delay/Vref sweep and use repeated module swaps and speed controls to narrow a cold-boot failure.
