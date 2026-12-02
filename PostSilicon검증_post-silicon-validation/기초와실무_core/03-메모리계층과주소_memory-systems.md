# 메모리 계층, 주소 변환과 데이터 일관성 | Memory Hierarchy, Address Translation, and Coherence

[Post-Silicon 검증 목차](../README.md) · [명령어와 프로세서](02-명령어와프로세서_cpu-architecture.md)

CPU의 저장 명령이 끝났다는 것, 다른 코어가 그 값을 읽었다는 것, 장치가 메모리에서 그 값을 가져갔다는 것은 서로 다른 관측입니다. 메모리 시험은 값이 저장된 위치, 읽는 주체, 주소 변환, 관측 시점을 함께 적는 데서 시작합니다.

## 레지스터, 캐시, 주기억장치

| 계층 | 주로 쓰이는 곳 | 설계와 검증에서 볼 것 |
| --- | --- | --- |
| CPU 레지스터 | 현재 연산의 입력이나 결과를 담습니다. | 명령이 지정한 레지스터와 자료 폭을 확인합니다. |
| SRAM 기반 캐시 | 자주 사용하는 명령과 데이터를 CPU 가까이 보관합니다. | 라인 크기, 적중률, 쓰기 정책, 공유 범위를 확인합니다. |
| SRAM 스크래치패드 | 일부 칩에서 명시적으로 읽고 쓰는 온칩 저장 공간입니다. | 어떤 주소를 어떤 코어와 장치에서 읽을 수 있는지 확인합니다. |
| DRAM 주기억장치 | 프로그램과 데이터의 넓은 작업 공간으로 쓰입니다. | 채널, 랭크, 뱅크, 타이밍, 트레이닝, ECC를 확인합니다. |
| SSD·플래시 등 비휘발성 저장장치 | 전원 차단 뒤에도 유지할 실행 파일과 데이터를 저장합니다. | 파일의 쓰기 완료, 장치까지 전달된 기록, 전원 차단 뒤 지속성을 각각 확인합니다. |

SRAM의 전형적인 셀은 전원이 켜져 있을 때 회로 상태를 유지합니다. DRAM의 전형적인 셀은 커패시터의 전하를 저장하고 시간이 지나면 새로 고쳐야 합니다. 캐시는 주소가 가까운 데이터를 한꺼번에 가져옵니다. 같은 데이터를 다시 쓰는 시간 지역성과 가까운 주소를 쓰는 공간 지역성 덕분에, CPU가 매번 주기억장치까지 접근할 필요가 줄어듭니다. 캐시의 물리 구조와 계층 수는 제품에서 확인합니다. [Intel SDM Vol. 3, Memory Cache Control](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) · [저장소의 DRAM 셀과 주변 회로](../../반도체설계_semiconductor-design/06-DRAM셀과주변회로_dram-design.md)

캐시 라인의 태그는 해당 라인이 어느 주소의 데이터인지 구분하는 정보입니다. 세트 연관 캐시는 주소로 후보가 들어갈 세트를 고른 뒤 그 세트에 있는 여러 자리(way)의 태그를 비교합니다. 4-way 세트 하나에 서로 다른 주소 다섯 곳이 계속 몰리면, 전체 캐시가 남아도 그 세트에서 교체가 반복될 수 있습니다. 적중 시간이 1 ns이고 미스 확률이 5%, 미스의 추가 비용이 20 ns인 교육용 단일 계층에서는 평균 접근 시간이 `1 + 0.05 × 20 = 2 ns`입니다. 실제 코어는 여러 접근을 겹칠 수 있으므로 이 평균을 프로그램 전체 실행 시간으로 환산할 때는 추가 관측이 필요합니다.

캐시를 쓸 때에는 데이터가 다음 계층으로 언제 전달되는지도 중요합니다. Write-through 방식은 변경을 하위 계층에도 전달합니다. Write-back 방식은 캐시의 사본을 바꾸고, 아래 계층에 아직 반영하지 않은 라인을 더티(dirty)로 표시합니다. 더티 라인은 교체되거나 규칙에 따라 정리될 때 아래 계층으로 기록될 수 있습니다. 그래서 비일관 장치는 CPU가 자신의 캐시에서 읽은 최신 결과와 다른 바이트를 볼 수 있습니다. 어떤 영역을 캐시할 수 있는지, 어떤 쓰기 정책이 쓰이는지는 CPU의 메모리 속성과 시스템을 확인합니다. [Intel SDM Vol. 3, Memory Types](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) · [Linux 메모리 배리어 가이드, Cache Coherency vs DMA](https://docs.kernel.org/core-api/wrappers/memory-barriers.html)

## DRAM의 주소와 타이밍

주소는 메모리 컨트롤러에서 채널, 랭크, 뱅크, 행(row), 열(column) 등으로 해석됩니다. 채널은 독립적으로 동작할 수 있는 인터페이스이고, 랭크는 하나의 선택 단위로 동작하는 칩 묶음입니다. 뱅크는 DRAM 내부의 배열 단위입니다. 일반적인 읽기에서는 뱅크의 행을 활성화한 뒤 열을 선택합니다. 원하는 행이 이미 열려 있으면 열 읽기를 시작할 수 있고, 같은 뱅크의 다른 행이 열려 있으면 먼저 기존 행을 닫아야 합니다. 어떤 주소 비트가 어디로 매핑되는지와 행을 열어두는 정책은 컨트롤러 설정을 따릅니다. [Linux EDAC, Main Concepts](https://docs.kernel.org/driver-api/edac.html) · [Micron, DDR5 SDRAM New Features, Bank Groups와 Refresh](https://assets.micron.com/adobe/assets/urn%3Aaaid%3Aaem%3A5ea148c8-e3fe-489e-8489-99b1b9cdcd3c/renditions/original/as/ddr5-new-features-white-paper.pdf)

- `tRCD`는 행 활성화에서 열 명령까지 지켜야 하는 시간입니다. `tRP`는 행 프리차지(닫기)에서 다음 활성화까지 필요한 시간입니다.
- `CL`은 읽기 명령과 첫 데이터 사이의 지연을 클록 수로 나타내는 CAS 지연입니다. 컨트롤러 대기, 앞선 명령, 주기적 리프레시, CPU 캐시 접근 시간까지 포함한 시스템 지연은 별도로 측정합니다.
- DDR(Double Data Rate)은 데이터 전송률을 초당 전송 수(MT/s)로 표시합니다. 가상의 DDR5-5600 구성에 `CL = 46`을 적용하면 메모리 클록은 2.8 GHz이고, `46 ÷ 2.8 GHz ≈ 16.4 ns`입니다. [Micron DDR5 부품 목록과 데이터시트](https://www.micron.com/content/micron/us/en/products/memory/dram-components/ddr5-sdram.html)
- 부팅 중 트레이닝은 데이터와 스트로브의 시간 관계를 맞추는 절차입니다. 특정 주파수나 특정 채널에서만 시작에 실패한다면 마지막 통과 단계, 랭크·바이트 레인, 주파수, 온도, 보드·모듈 조합을 남깁니다. 전송 부하 중 오류와 초기 트레이닝 실패는 따로 기록합니다. [AMD Memory Interface Generator PG150 v1.4, Initialization and Calibration Sequence](https://docs.amd.com/r/en-US/mig/Memory-Initialization-and-Calibration-Sequence?contentId=92onZUhJDjmjtS03tzlFVw)

데이터 폭 합계가 64비트인 DDR5-5600 전송 경로의 원시 대역폭은 `5,600 × 10⁶ 전송/s × 8 B/전송 = 44.8 GB/s`입니다. 32비트 서브채널 두 개를 합한 폭이 64비트라면 여기에서 두 배를 다시 곱하지 않습니다. 같은 총폭을 가진 독립적인 경로 두 개를 동시에 쓰는 구성의 계산 상한은 89.6 GB/s입니다. 연속 복사 실험에서는 읽기와 쓰기가 모두 메모리 트래픽을 만들 수 있으므로, 프로그램이 처리한 바이트와 메모리 인터페이스로 흐른 바이트의 집계 기준을 명시합니다. [Micron, DDR5 SDRAM New Features, Performance Improvement](https://assets.micron.com/adobe/assets/urn%3Aaaid%3Aaem%3A5ea148c8-e3fe-489e-8489-99b1b9cdcd3c/renditions/original/as/ddr5-new-features-white-paper.pdf)

## MMU, TLB, IOMMU

```mermaid
flowchart LR
    V["CPU 가상 주소"] --> M["CPU MMU<br/>TLB와 페이지 테이블"]
    M --> P["플랫폼의 물리 메모리 주소"]
    VIO["장치가 사용하는 DMA 주소"] --> I["장치 경로의 변환<br/>예시 IOMMU"]
    I --> P
    P --> D["메모리 컨트롤러<br/>채널과 DRAM"]
```

가상 주소는 프로그램이 보는 주소입니다. MMU(Memory Management Unit)는 페이지 테이블을 이용해 가상 주소를 물리 주소로 바꾸고 접근 권한을 검사합니다. TLB(Translation Lookaside Buffer)는 최근 변환을 보관합니다. TLB에 변환이 없어도 페이지 테이블에서 유효한 항목을 찾으면 접근을 계속할 수 있습니다. 매핑이나 권한 등 접근 조건을 만족하지 못할 때는 페이지 폴트가 날 수 있고, 운영체제가 요구 페이징으로 정상 처리하는 경우도 있습니다. [Linux 커널, Page Tables의 MMU·TLB·Page Faults](https://docs.kernel.org/mm/page_tables.html) · [Linux 커널의 변경된 페이지 테이블과 TLB 동기화](https://docs.kernel.org/core-api/cachetlb.html)

4 KiB 페이지를 가정하면 아래 12비트는 페이지 안의 오프셋입니다. 가상 페이지 시작 `0x00401000`이 물리 페이지 `0x0009A000`에 연결되어 있을 때, `0x00401234`의 오프셋은 `0x234`이므로 물리 주소는 `0x0009A234`입니다. IOMMU를 지원하는 별도의 장치 경로에서 DMA 주소 `0x20001234`가 같은 물리 바이트로 변환되도록 매핑할 수도 있습니다. 장치에는 플랫폼의 DMA API가 반환한 주소를 전달합니다. 맵이 없는 DMA 주소나 잘못된 접근 방향은 장치 쪽 오류를 유발할 수 있습니다. [Linux DMA 매핑 안내, CPU and DMA addresses](https://docs.kernel.org/core-api/dma-api-howto.html#cpu-and-dma-addresses)

NUMA(Non-Uniform Memory Access) 시스템에서는 실행 코어와 메모리의 위치에 따라 거리가 달라집니다. 로컬 메모리와 다른 노드의 메모리를 비교할 때에는 스레드를 어디에서 실행했는지, 어떤 정책으로 페이지를 할당했는지, 측정 중 스레드나 페이지가 이동했는지를 확인합니다. 같은 총용량이어도 작업 분담과 데이터 배치에 따라 지연·대역폭이 달라질 수 있습니다. [Linux 커널, NUMA Memory Policy](https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html)

## 캐시 일관성, 메모리 순서, 완료

캐시 일관성(coherence)은 같은 주소의 변경을 일관성에 참여하는 주체들이 어떻게 공유하는지에 관한 규칙입니다. 예를 들어 MESI 모델에서는 라인 상태를 수정된 단독 사본(M), 수정되지 않은 단독 사본(E), 공유 사본(S), 무효(I)로 설명합니다. 두 코어가 같은 라인을 공유하는 동안 한 코어가 그 라인을 쓰려면, 쓰기 권한을 얻고 다른 코어의 사본을 무효화하는 흐름이 생길 수 있습니다. 실제 프로토콜에는 구현별 추가 상태와 제어가 있습니다. 모든 장치가 같은 일관성 영역에 들어가는지도 포트와 메모리 속성에 따라 확인합니다. [Arm Cortex-A76AE TRM r0p0, Data Cache Coherency](https://support.arm.com/documentation/101392/0000/functional-description/level-1-memory-system/cache-behavior/data-cache-coherency) · [Arm AMBA 규격의 CHI](https://www.arm.com/architecture/system-architectures/amba/amba-specifications)

| 질문 | 개념 | 예 |
| --- | --- | --- |
| 같은 주소의 값은 누가 볼 수 있나요? | 캐시 일관성과 데이터 가시성 | 비일관 DMA 경로에서는 CPU가 쓴 더티 캐시 라인이 장치에 아직 보이지 않을 수 있습니다. |
| 여러 값은 어느 순서로 보이나요? | 메모리 순서와 동기화 | 생산자가 본문을 채운 다음 준비 플래그를 게시하고, 소비자는 적절한 획득 연산 뒤 본문을 읽습니다. 언어와 플랫폼이 정한 원자 연산·락·배리어를 사용합니다. |
| 요청을 언제 끝났다고 볼 수 있나요? | 완료와 버퍼 소유권 | 장치의 완료 상태와 DMA 매핑의 소유권 규칙을 확인한 뒤 CPU가 데이터를 읽습니다. |

캐시 일관성만으로 서로 다른 주소의 관측 순서나 장치의 전송 완료를 정할 수 없습니다. 메모리 배리어는 순서를 보장하는 역할이 있고, 비일관 장치의 캐시 유지보수에는 따로 DMA API를 사용합니다. `volatile`만으로 C 스레드 간의 동기화나 장치와의 버퍼 인계를 처리할 수는 없습니다. [Linux 메모리 배리어 가이드, Cache Coherency vs DMA 및 SMP Barrier Pairing](https://docs.kernel.org/core-api/wrappers/memory-barriers.html) · [Linux DMA 매핑 안내](https://docs.kernel.org/core-api/dma-api-howto.html)

라인이 64바이트인 모델에서 두 코어가 각각 `0x1008`과 `0x1030`에 있는 독립 카운터를 자주 수정하면, 두 값은 `0x1000–0x103F` 한 라인을 공유합니다. 각 코어가 별개의 변수만 써도 라인의 쓰기 권한이 오가며 느려질 수 있습니다. 이를 거짓 공유(false sharing)라고 합니다. 카운터를 다른 라인으로 분리해 같은 작업을 반복하고, 처리량과 일관성 관련 이벤트를 비교해 확인합니다. [Linux 커널, False Sharing](https://docs.kernel.org/kernel-hacking/false-sharing.html)

## ECC와 메모리 오류의 기록

ECC(Error Correcting Code)는 데이터와 함께 저장한 검사 정보를 이용해 오류를 검출하고 정해진 범위를 정정합니다. SECDED는 단일 비트를 정정하고 이중 비트 오류를 검출하는 코드의 예입니다. DDR5 칩 내부의 온다이 ECC는 DRAM 배열 내부를 처리하는 기능입니다. 컨트롤러와 모듈 사이의 경로까지 고려하는 시스템 ECC는 별도의 지원이 필요합니다. 어떤 부분이 보호되는지와 어떤 오류가 보고되는지는 시스템 구성을 확인합니다. [Micron DDR5 SDRAM New Features, On-Die ECC](https://assets.micron.com/adobe/assets/urn%3Aaaid%3Aaem%3A5ea148c8-e3fe-489e-8489-99b1b9cdcd3c/renditions/original/as/ddr5-new-features-white-paper.pdf) · [SECDED 계산과 검증 예제](../../설계와검증사례_engineering-cases/ECC의단일비트정정과이중비트검출_ecc-secded.md)

RAS는 신뢰성(Reliability), 가용성(Availability), 유지보수성(Serviceability)을 뜻합니다. Linux의 EDAC는 지원되는 플랫폼의 하드웨어 오류 정보를 모읍니다. 정정된 오류(CE)와 정정되지 않은 오류(UE)를 구분하고, 시험 구간의 증가량, 가능한 주소·채널·랭크, 시험의 온도와 모듈 위치를 함께 기록합니다. 통계가 노출되지 않는 장비에서는 0건과 읽을 수 없음도 구분합니다. [Linux 커널, RAS의 ECC·CE·UE 설명](https://docs.kernel.org/6.11/admin-guide/RAS/main.html) · [Linux EDAC 드라이버 인터페이스](https://docs.kernel.org/driver-api/edac.html)

## 증상으로 다음 시험 고르기

| 관측 | 분리 시험 |
| --- | --- |
| CPU만 처리하면 맞지만 DMA를 거치면 이전 값이 나옵니다. | 같은 요청의 CPU 가상 주소, 장치 DMA 주소, 버퍼의 방향·소유권과 동기화 시점을 대조합니다. |
| 일정 크기 이상에서 성능이 급격히 떨어집니다. | 작업 집합 크기, 연속·임의 접근, CPU와 메모리 노드를 하나씩 바꾸고 캐시 미스나 DRAM 트래픽을 봅니다. |
| 긴 시험에서 ECC 정정 카운터가 늘어납니다. | 시간 대비 증가율과 모듈·채널·온도를 기록합니다. 승인된 교차 시험에서 증거가 모듈을 따라가는지 보드 경로에 남는지 봅니다. |

## 연습문제

1. 4 KiB 페이지에서 `0x80003FFC`로 시작하는 8바이트 접근은 한 페이지에 들어갈까요? 첫 페이지에 4바이트, 다음 페이지에 4바이트가 놓입니다. 두 페이지의 매핑과 접근 권한이 모두 필요합니다.
2. DDR5-5600에서 데이터 폭이 32비트인 경로의 계산 상한은 얼마인가요? 한 전송당 4 B를 곱해 22.4 GB/s입니다. 사용하는 경로가 여러 개라면 실제로 동시에 쓸 수 있는지 확인합니다.
3. 캐시 라인이 64바이트일 때 정렬된 영역의 `0x1040`과 `0x107F`에서 각각 1바이트를 쓰면 같은 라인일까요? 같은 라인입니다. 다음 라인은 `0x1080`부터입니다.
