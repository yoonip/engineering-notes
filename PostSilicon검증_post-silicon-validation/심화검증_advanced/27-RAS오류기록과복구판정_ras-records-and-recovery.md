# RAS 오류 기록과 복구 판정 | RAS Error Records and Recovery

[심화 검증 목차](README.md) · [메모리 계층과 주소](../기초와실무_core/03-메모리계층과주소_memory-systems.md) · [PVT와 제품 검증](../기초와실무_core/09-PVT와제품검증_characterization-and-qualification.md)

기능 시험이 성공했어도 장치가 내부 오류를 정정했을 수 있습니다. 반대로 오류 로그가 많아도 같은 사건을 펌웨어와 드라이버가 각각 기록했을 수 있습니다. RAS(신뢰성·가용성·서비스성) 시험에서는 오류를 검출한 위치, 보고한 주체, 제품이 선택한 복구, 원래 데이터나 업무가 이후에도 올바른지까지 확인합니다.

## 기록의 종류와 범위

| 기록 | 먼저 보이는 정보 | 확인이 필요한 경계 |
| --- | --- | --- |
| 메모리 컨트롤러와 EDAC | 정정 가능·불가능 여부, 제공된다면 채널·DIMM·주소 | 주소 필드 유효 여부, 플랫폼별 인터리브 매핑, 개별 장치와 전체 집계의 관계 |
| CPU의 하드웨어 오류 기록 | 아키텍처에 따른 오류 뱅크·원인·상태 | 해당 코어가 발견했는지, 코어나 캐시가 원인이었는지 |
| PCIe AER | 보고 지점과 종류, 심각도, 기능 식별자 | 보고한 포트와 영향을 받은 장치, 링크와 드라이버의 복구 범위 |
| APEI·CPER | 플랫폼이 정한 하드웨어 오류와 여러 종류의 데이터 섹션 | 필드별 유효 표시, 펌웨어가 보고한 시점과 커널 관측 시각 |
| 재부팅 후 보존 로그 | 재시작 전에 기록할 수 있었던 커널 메시지 | pstore 백엔드와 보존 범위, 갑작스러운 전원 단절 여부 |

CPER(Common Platform Error Record)은 다양한 하드웨어 오류를 기술하는 표준 형식입니다. 같은 레코드에 프로세서, 메모리, PCIe 등 서로 다른 종류의 정보가 담길 수 있습니다. 필드에 숫자가 있어도 유효 비트가 없다면 그 값을 물리 주소나 장치 ID로 해석하지 않습니다. EDAC에 숫자가 노출되지 않는 장비에서는 계수 확인 불가로 기록합니다. [UEFI 2.10, CPER 섹션과 유효 필드](https://uefi.org/specs/UEFI/2.10/Apx_N_Common_Platform_Error_Record.html) · [Linux APEI 로그 형식](https://docs.kernel.org/firmware-guide/acpi/apei/output_format.html) · [Linux EDAC](https://docs.kernel.org/driver-api/edac.html) · [Linux ramoops](https://docs.kernel.org/admin-guide/ramoops.html)

## 사건을 연결하는 순서

```mermaid
flowchart LR
  A["호스트·장치·부팅 식별"] --> B["같은 시간 구간과 유효 필드 확인"]
  B --> C["원래 오류·보고·복구 기록 대조"]
  C --> D["첫 실패가 발생한 계층 좁히기"]
  D --> E["서비스와 데이터 재검증"]
```

가능하면 부팅 ID, 슬롯·장치 ID, 보드와 펌웨어 리비전, 보고 주체, 하드웨어 레코드 ID, 요청 ID와 시간을 한 행으로 연결합니다. 카운터 차이는 같은 수명에 해당하는 값을 뺍니다. 재부팅이나 장치 리셋으로 120이 3이 됐다면 −117건의 오류로 해석할 수 없습니다. 120까지의 구간과 새 카운터의 구간을 나누고, 마지막 스냅샷이나 정지 시점이 없어 총량을 확인할 수 없다면 그 범위를 명시합니다.

## 종합 사례 · 재시작 뒤 장치는 보이지만 데이터가 달라짐

다음은 오류 보고와 복구 단계를 구분하기 위한 가상 기록입니다.

| 순서 | 관측 | 판단할 수 있는 범위 |
| --- | --- | --- |
| 1 | 루트 포트가 정정 가능한 PCIe 오류를 보고합니다. | 해당 PCIe 경로에서 이벤트가 보고됐습니다. |
| 2 | 같은 시험 창에 응용 요청 71번이 시간 초과됐습니다. | 응용이 요청 71번의 기한 내 완료를 보지 못했습니다. |
| 3 | 장치 복구 뒤 호스트에서 PCI 기능이 다시 보입니다. | 장치의 열거가 확인됐습니다. |
| 4 | 새 큐에서 요청 1번이 완료됐지만 데이터 세대가 이전 값입니다. | 완료는 기록됐고 응용 데이터 요구사항은 실패했습니다. |

1과 2가 가까운 시각에 발생해도 바로 인과관계를 확정하지 않습니다. 그 포트의 장치 트리, 하드웨어의 오류 심각도, 트랜잭션과 큐의 완료 기록, 같은 부하에서 오류나 타임아웃이 반복되는지 확인합니다. 3에서 기능 복구를 선언하기 전에 4를 대조합니다. 새 세션의 번호와 이전 세션의 번호가 겹칠 수 있다면 세션과 요청 ID를 함께 비교합니다. [Linux PCIe AER 문서](https://docs.kernel.org/PCI/pcieaer-howto.html) · [Linux PCI 복구 단계](https://docs.kernel.org/PCI/pci-error-recovery.html)

복구 시간에는 복구 절차를 시작한 때부터 서비스의 첫 정상 완료까지 포함합니다. 제품이 자동으로 오류를 정정한다는 사실, 드라이버가 I/O를 재개했다는 사실, 사용자 작업이 중복 적용 없이 완료됐다는 사실을 각각 기록합니다. 검증자가 최종적으로 넘길 자료는 최초 오류 기록과 시간, 복구 단계별 결과, 데이터 대조, 아직 관측하지 못한 조건입니다.

## English summary

Treat error detection, reporting, and recovery as separate events. This chapter correlates memory, PCIe, firmware, and persistent logs, then checks service recovery and data integrity end to end.
