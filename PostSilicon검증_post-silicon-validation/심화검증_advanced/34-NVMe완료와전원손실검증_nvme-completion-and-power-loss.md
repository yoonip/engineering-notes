# NVMe 완료와 전원 손실 검증 | NVMe Completion and Power-Loss Validation

[Post-Silicon 검증 목차](../README.md) · [저장장치와 파일시스템](../기초와실무_core/16-저장장치와파일시스템_storage-and-persistence.md) · [DMA 버퍼와 리셋 경계](29-DMA버퍼와리셋경계_dma-buffer-lifecycle.md)

쓰기 명령에 성공 응답이 왔는데 전원 재인가 뒤 이전 데이터가 보일 수 있습니다. 먼저 그 명령이 완료를 무엇으로 정의했는지 확인합니다. NVMe 전원 손실 시험에서는 제출과 완료, 비휘발성 저장, 복구 후 읽기를 따로 기록해야 결과를 판단할 수 있습니다. 여기서는 PCIe로 연결된 NVMe 컨트롤러를 다룹니다.

## SQ에서 CQ까지

```mermaid
flowchart LR
  H["호스트가 SQ에 명령을 기록"] --> D["SQ Tail 도어벨에 새 위치를 알림"]
  D --> V["컨트롤러가 명령을 가져와 실행"]
  V --> C["CQ에 SQID·CID·상태·Phase 기록"]
  C --> R["호스트가 새 항목과 요청 대응을 확인"]
  R --> A["CQ Head 도어벨로 소비 위치를 알림"]
  V -.->|"쓰기의 저장 조건은 명령에 따름"| S["휘발성 캐시 또는 비휘발성 매체"]
```

호스트는 SQ(Submission Queue)의 항목을 채우고 SQ Tail 도어벨에 새 위치를 알립니다. 도어벨은 컨트롤러에 큐 위치 변화를 전달하는 인터페이스입니다. 컨트롤러는 SQ 항목을 순서대로 가져오되 명령의 실행과 완료 순서는 달라질 수 있습니다. 완료는 CQ(Completion Queue)에 기록되며, 하나의 CQ가 여러 SQ의 완료를 받을 수 있습니다. 호스트는 처리한 CQ 위치를 CQ Head 도어벨로 알립니다. 인터럽트가 여러 완료를 한꺼번에 알릴 수도 있으므로 완료 수는 해당 CQ 항목을 기준으로 셉니다. [NVM Express Base Specification 2.3, 호스트·컨트롤러 큐 모델](https://nvmexpress.org/wp-content/uploads/NVM-Express-Base-Specification-Revision-2.3-2025.08.01-Ratified.pdf#page=45)

| 용어 | 읽는 뜻 | 검증에서 확인할 것 |
| --- | --- | --- |
| CQE | 완료 큐의 한 항목입니다. | 새 항목 여부, 요청 대응, 완료 상태를 차례로 확인합니다. |
| SQID와 CID | SQ를 나타내는 번호와 호스트가 배정한 명령 번호입니다. | 실행 중인 한 SQ에서 중복 CID가 없고, 공유 CQ에서는 두 값을 함께 매칭하는지 봅니다. |
| SQHD | 컨트롤러가 가져간 SQ 항목의 위치를 알려 주는 SQ Head 포인터입니다. | 제출 슬롯을 재사용할 수 있다는 정보와 명령의 성공 완료를 구별합니다. |
| Phase Tag | CQ 슬롯의 이전 기록과 이번 순환에 게시된 기록을 구별하는 비트입니다. | 큐가 한 바퀴 돌 때 예상 비트가 바뀌는지 봅니다. CQ를 다시 만들 때의 초기값도 확인합니다. |
| SCT·SC | 완료 상태의 종류(Status Code Type)와 해당 코드(Status Code)입니다. | 새 CQE의 코드에서 성공·오류를 읽고, 호스트 드라이버가 별도로 보고한 제한 시간과 구분합니다. |
| NSID·LBA | 네임스페이스 식별자와 그 안의 논리 블록 주소입니다. | 쓰기, Flush, 복구 읽기가 각각 어느 범위를 대상으로 했는지 확인합니다. |

호스트가 새 CQ를 만들 때 슬롯의 Phase Tag를 0으로 초기화하면, 처음 게시되는 항목의 Phase Tag는 1입니다. 컨트롤러가 끝에서 처음으로 돌아갈 때에는 새로 게시하는 항목의 Phase Tag가 0으로 바뀌고, 다음 순환에서 다시 1이 됩니다. 호스트는 현재 읽을 슬롯과 예상 비트가 맞을 때 새 항목으로 처리합니다. 이 1비트는 큐의 순환을 구별하는 값입니다. 리셋 앞뒤에 찍힌 로그의 같은 CID를 구분하려면 별도의 큐 생성 번호나 시험 세대 번호가 필요합니다. [NVM Express Base 2.3 §4.2, CQE 필드](https://nvmexpress.org/wp-content/uploads/NVM-Express-Base-Specification-Revision-2.3-2025.08.01-Ratified.pdf#page=164) · [같은 문서 §4.2.4, Phase Tag](https://nvmexpress.org/wp-content/uploads/NVM-Express-Base-Specification-Revision-2.3-2025.08.01-Ratified.pdf#page=175)

## 성공 완료 뒤에 어떤 데이터가 남아야 하나

| 조건 | 성공 완료가 보장하는 범위 | 진단에서 볼 점 |
| --- | --- | --- |
| 일반 Write, 휘발성 쓰기 캐시(VWC)가 사용 중 | 컨트롤러가 명령을 성공으로 완료했습니다. 데이터가 아직 휘발성 캐시에 있을 수 있습니다. | Identify·Feature에 나타난 캐시 지원 및 활성 상태와 제품의 보존 조건을 확인합니다. |
| Write에 FUA(Force Unit Access) 설정 | 해당 Write의 논리 블록 데이터와 관련 메타데이터를 비휘발성 매체에 기록한 뒤 완료합니다. | FUA가 실제 명령에 반영됐는지 확인합니다. 다른 쓰기와의 순서나 보존 여부는 따로 확인합니다. |
| 지정 네임스페이스의 Flush | 해당 범위에서 Flush 제출 전에 컨트롤러가 완료한 명령의 데이터와 메타데이터를 비휘발성 매체에 반영합니다. | 앞선 쓰기가 완료된 뒤 Flush를 제출했는지와 Flush 자체의 성공을 확인합니다. |

Write와 Flush를 큐에 그 순서로 넣었다는 사실만으로 Write가 Flush의 보장 범위에 들어간다고 판단하기 어렵습니다. 순서를 시험하려면 앞선 Write의 성공 CQE를 관측한 뒤 Flush를 제출하고, Flush가 성공했음을 기록합니다. 다른 요청의 혼입이 있으면 해당 네임스페이스, 큐, 논리 블록을 구분합니다. 휘발성 캐시가 없거나 비활성이면 Flush가 성공해도 별도의 캐시 배출이 발생하지 않을 수 있습니다. PLP(Power-Loss Protection)를 제공한다는 제품 문구는 어떤 데이터와 전원 조건을 보호하는지 제품 명세와 합격 기준으로 확인합니다. [NVM Express Base 2.3 §7.2 Flush](https://nvmexpress.org/wp-content/uploads/NVM-Express-Base-Specification-Revision-2.3-2025.08.01-Ratified.pdf#page=527) · [NVM Command Set 1.2, Figure 70의 Write FUA](https://nvmexpress.org/wp-content/uploads/NVM-Express-NVM-Command-Set-Specification-Revision-1.2-2025.08.01-Ratified.pdf#page=55) · [OCP 데이터센터 SSD 규격의 PLP 요구사항 예](https://www.opencompute.org/documents/datacenter-nvme-ssd-specification-v2-7-final-pdf-1/#page=15)

Linux 블록 계층에서 `REQ_PREFLUSH`는 해당 I/O를 시작하기 전에 앞서 완료한 쓰기의 보존을 요구하고, `REQ_FUA`는 해당 I/O가 보존된 뒤 완료를 알리도록 요구합니다. 장치 기능에 따라 블록 계층이 추가 Flush를 사용해 의미를 제공할 수 있습니다. 파일 수준에서는 `fsync()`의 반환과 파일시스템 메타데이터까지 따로 살펴봅니다. 새 파일 이름의 보존까지 필요한 경우에는 디렉터리 항목에 대한 동기화도 확인합니다. [Linux 블록 계층 쓰기 캐시 제어](https://docs.kernel.org/block/writeback_cache_control.html) · [Linux fsync(2)](https://man7.org/linux/man-pages/man2/fsync.2.html)

## 가상 판정표 · 이전 세대와 새 세대 읽기

아래는 모형에서 4 KiB 논리 블록 두 개를 한 명령으로 갱신한 가상 기록입니다. 전체 길이는 8 KiB입니다. 이전 세대 A가 보존됐음을 시작 전에 확인했고, 새 세대 B는 시험기가 따로 보관한 바이트 패턴입니다. 8 KiB는 전원 손실 때 보장하는 원자적 쓰기 크기(AWUPF 또는 NAWUPF) 이내이고, 명령이 해당 경계를 넘지 않는다고 가정합니다. 휘발성 캐시는 활성 상태이고 같은 범위에 다른 쓰기가 없으며, 정상적인 종료 절차가 끝나기 전에 장치의 주전원이 차단됐다고 둡니다.

| 모형이 남긴 전원 차단 직전의 증거 | 복구 뒤 읽은 전체 범위 | 이 조건에서의 판정 |
| --- | --- | --- |
| 일반 Write 성공, Flush를 아직 제출하지 않음 | 전체 A | 이전 또는 새 세대 전체를 허용한 판정에서 통과합니다. |
| 일반 Write 성공, Flush를 아직 제출하지 않음 | 첫 블록은 A, 둘째 블록은 B | 이 예에서 정한 전원 손실 원자성 위반입니다. |
| 일반 Write 성공을 본 뒤 같은 NSID에 Flush 제출, Flush 성공 | 전체 A | 보존 요구에 실패합니다. 이 조건에서는 전체 B가 기대값입니다. |
| B의 FUA Write 성공 | 전체 B | 해당 쓰기의 보존과 바이트 일치가 관측됐습니다. |
| FUA Write 완료를 관측하기 전에 기한이 지남, 이후 전원 차단 | 전체 B | B는 보존된 것으로 관측됐지만, 기한 내 완료 요구는 통과하지 못했습니다. |

원자성은 전원 손실 뒤 이전 값과 새 값이 섞이지 않는 범위를 설명합니다. 지속성은 어떤 완료 뒤 어느 세대가 반드시 남아야 하는지를 설명합니다. 크기가 보장 범위를 넘거나 지정된 원자성 경계를 가로지르면 표의 동일 판정 규칙을 그대로 적용할 수 없습니다. 복구 뒤 읽기 상태, 논리 블록 주소와 길이, 전체 바이트를 독립 기준과 대조합니다. 세대 번호나 체크섬은 실패 조사에 유용하고, 전체 예상 바이트와 비교하면 어느 위치가 틀렸는지 알 수 있습니다. [NVM Command Set 1.2 §2.1.4.3, 전원 손실 원자성과 지속성](https://nvmexpress.org/wp-content/uploads/NVM-Express-NVM-Command-Set-Specification-Revision-1.2-2025.08.01-Ratified.pdf#page=16)

교육용으로는 인메모리 모형이나 폐기 가능한 가상 디스크 이미지에서 사건 순서와 판정 기준을 확인합니다. 실물의 전원 손실 검증은 승인된 시험용 매체와 전원을 통제하는 치구를 갖춘 환경에서 수행합니다. 명령 제출·CQE 관측과 실제 전압 강하 시점을 별도로 기록합니다. 전원 차단 제어에 성공했다고 표시된 시각과 DUT 전압이 실제로 내려간 시각은 달라질 수 있습니다. 전원 손실, 컨트롤러 리셋, 호스트 재부팅도 같은 시험으로 합치지 않습니다.

## 리셋 경계를 넘긴 완료의 사례

가상 로그에서 12세대의 SQ 3, CID 47에 Write를 제출하고 50 ms 제한 시간이 지났습니다. 리셋 뒤 13세대의 새 SQ 3에서 다시 CID 47이 나왔습니다. 두 행을 SQID·CID만으로 합치면 이전 명령의 관측 지연을 새 명령의 성공 시간으로 잘못 기록할 수 있습니다. 시험기는 소프트웨어 요청 ID와 큐 생성 세대를 붙입니다. 12세대의 지연 보고, 13세대의 완료, 재시작 뒤 유효한 데이터를 각각 별도 증거로 남깁니다. 같은 세대에서 한 요청의 완료가 두 번 보고된 경우에도 두 번째 보고로 성공 건수를 늘리지 않습니다. 로그가 중복됐는지와 실제 CQ 소비가 중복됐는지는 CQ 슬롯·Phase와 요청 상태를 대조합니다.

제한 시간 만료는 호스트가 기한까지 완료를 확인하지 못했다는 뜻입니다. 장치가 쓰지 않았다는 증거는 아닙니다. Linux 6.18의 PCIe NVMe 드라이버는 시간 초과 경로에서 CQ를 폴링해 늦게 관측된 완료를 확인할 수 있고, 상태에 따라 Abort나 리셋 경로로 이어질 수 있습니다. 같은 논리 블록에 대한 재시도나 후속 쓰기는 미결 작업과 순서가 바뀌면 최종 세대를 바꿀 수 있으므로, 실제 검증에서는 관련 완료·장치 상태·복구 데이터를 대조합니다. [Linux 6.18 NVMe PCIe 드라이버, nvme_timeout](https://raw.githubusercontent.com/torvalds/linux/v6.18/drivers/nvme/host/pci.c)

## English summary

This chapter distinguishes PCIe NVMe queue submission, completion status, and data persistence. It explains queue phase and reset lifetimes, compares normal Write, Flush and FUA, and works through a synthetic power-loss verdict based on independent expected data.
