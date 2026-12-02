# CXL 메모리 확장과 NUMA 검증 | CXL Memory Expansion and NUMA Validation

[학습 목차](../README.md) · [메모리 계층과 주소](../기초와실무_core/03-메모리계층과주소_memory-systems.md) · [SoC와 인터페이스](../기초와실무_core/05-SoC와인터페이스_soc-and-interfaces.md) · [RAS 오류 기록과 복구](27-RAS오류기록과복구판정_ras-records-and-recovery.md)

서버에 메모리 확장 카드를 꽂으면 먼저 장치가 열거되고, 그다음에 호스트가 사용할 수 있는 메모리 주소 범위가 구성됩니다. 프로그램이 그 메모리에 페이지를 배정받았는지, 실제 접근이 CPU 캐시에서 끝났는지까지 확인해야 메모리 확장의 동작과 성능을 비교할 수 있습니다.

## 장치가 보이는 것과 메모리를 읽는 것

Type 3 CXL 장치는 호스트의 메모리 용량을 확장하는 용도로 쓰입니다. 장치와 구성에 따라 휘발성 메모리 또는 영속 메모리 범위를 제공할 수 있습니다. Type 3에서는 장치를 발견하고 구성하는 CXL.io와, 호스트가 장치 메모리를 읽고 쓰는 CXL.mem을 함께 사용합니다. CXL.cache는 장치 쪽에서 호스트 메모리를 캐시하는 용도의 별도 프로토콜입니다. [CXL 2.0 규격 §2.3의 Type 3 메모리 확장기](https://computeexpresslink.org/wp-content/uploads/2024/02/CXL-2.0-Specification.pdf#page=44) · [Linux CXL 장치 유형과 프로토콜](https://docs.kernel.org/driver-api/cxl/devices/device-types.html)

| 구분 | 직접 연결한 DDR | CXL Type 3 확장 메모리 |
| --- | --- | --- |
| CPU 캐시에서 찾지 못한 요청 | 호스트의 메모리 경로에서 해당 DDR 채널과 모듈로 갑니다. | 호스트 브리지와 CXL 링크를 거쳐 확장 장치의 컨트롤러로 갑니다. 구성에 따라 스위치를 지납니다. |
| OS에서 확인할 경계 | 펌웨어의 메모리 범위와 NUMA 노드, 실제 페이지의 배치 | 장치, 디코더와 메모리 영역, 시스템 RAM 또는 DAX 노출 방식, 실제 페이지의 배치 |
| 성능을 바꾸는 조건 | 소켓 간 경로, 채널 수·부하, DRAM 조직, CPU·메모리 배치 | 앞의 호스트 조건과 링크·스위치, 컨트롤러, 메모리 종류와 인터리브 |

직접 연결한 DDR이라도 다른 소켓에서 접근하면 같은 소켓의 DDR과 경로가 달라집니다. CXL 메모리가 언제나 느리거나 빠르다는 결론은 이 비교만으로 내릴 수 없습니다. 같은 CPU와 접근 패턴에서 실제 페이지 위치와 연결 경로를 기록합니다. [Linux CXL의 지연·대역폭 경로 계산](https://docs.kernel.org/next/driver-api/cxl/linux/access-coordinates.html) · [Linux NUMA 메모리 정책](https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html)

## 펌웨어 정보에서 엔드포인트까지

ACPI의 CEDT(CXL Early Discovery Table)는 CXL 호스트 브리지와 고정 메모리 윈도 정보 등을 전달합니다. CFMWS(CXL Fixed Memory Window Structure)는 호스트가 사용할 수 있는 물리 주소 구간과 호스트 브리지 대상, 인터리브 조건을 설명합니다. SRAT(Static Resource Affinity Table)는 프로세서·메모리와 근접성 도메인의 관계를, HMAT(Heterogeneous Memory Attribute Table)는 지원하는 플랫폼에서 그 경로의 지연·대역폭 특성 등을 알려 줍니다. HMAT의 표 값은 실행한 작업에서 얻은 계측값과 구분합니다. [Linux CXL ACPI 테이블](https://docs.kernel.org/driver-api/cxl/platform/acpi.html) · [Linux CXL 초기 부팅](https://docs.kernel.org/driver-api/cxl/linux/early-boot.html)

```mermaid
flowchart TD
  F["펌웨어의 CEDT·SRAT·HMAT"] -.->|"주소 창·토폴로지 정보"| R
  H["호스트 물리 주소의 요청"] --> R["루트 디코더와 호스트 브리지"]
  R -->|"직결 예"| A
  R -->|"스위치가 있는 구성"| S["스위치 디코더에서 하위 경로 선택"]
  S --> A["엔드포인트 0의 HDM 디코더 · 장치 물리 주소"]
  S --> B["엔드포인트 1의 HDM 디코더 · 장치 물리 주소"]
```

HDM(Host-Managed Device Memory) 디코더는 요청이 지나갈 위치와 최종 장치의 주소를 정하는 데 쓰입니다. 보통 Linux 드라이버는 루트·스위치 디코더가 HPA(Host Physical Address)를 전달하고, 엔드포인트 디코더가 이를 DPA(Device Physical Address)로 변환하는 구조로 모델링합니다. 플랫폼이 정규화 주소를 쓰면 데이터 패브릭에서 주소를 먼저 변환하는 경우도 있으므로 실제 주소 관계는 플랫폼의 문서와 디코더 기록으로 확인합니다. [Linux CXL 드라이버의 디코더 설명](https://docs.kernel.org/driver-api/cxl/linux/cxl-driver.html#decoders) · [Linux CXL 주소 변환과 ACPI PRM](https://docs.kernel.org/driver-api/cxl/conventions/cxl-atl.html)

## 계산 예제 · 256바이트씩 두 장치에 나누기

아래는 단순한 2-way 인터리브에서 두 장치의 영역 시작 DPA를 각각 0이라고 둔 설명용 모델입니다. 주소 창의 시작 HPA는 플랫폼의 정렬 조건을 만족한다고 가정합니다. 계산은 영역 시작점에서부터 연속한 256바이트 묶음을 대상 0과 1에 번갈아 보내는 경우입니다. 장치와 경로가 여러 단계에 걸친 설정에는 해당 디코더와 주소 변환 규칙을 적용합니다.

| 영역 시작부터의 HPA 오프셋 | 묶음 번호 | 대상 | 해당 장치 영역의 DPA 오프셋 |
| --- | ---: | --- | --- |
| `0x0ff` | 0 | 0 | `0x0ff` |
| `0x100` | 1 | 1 | `0x000` |
| `0x200` | 2 | 0 | `0x100` |
| `0x350` | 3 | 1 | `0x150` |

`0x350`은 848입니다. 이를 256으로 나누면 몫 3, 나머지 80이 됩니다. 두 대상 중 `3 % 2 = 1`로 대상 1을 고릅니다. 이 대상이 앞에서 받은 묶음은 한 개이므로 `256 + 80 = 336`, 즉 `0x150`입니다. 장치 영역의 시작 주소가 0이 아니면 해당 시작 주소를 더합니다.

```python
def locate(offset):  # 영역 시작부터의 바이트 오프셋을 받습니다.
    stripe, within = divmod(offset, 256)  # 256바이트 묶음 번호와 그 안의 위치를 구합니다.
    return stripe % 2, stripe // 2 * 256 + within  # 대상 번호와 그 대상의 상대 주소를 돌려줍니다.

for offset in (0x0ff, 0x100, 0x200, 0x350):  # 묶음 경계 전후와 그다음 묶음을 확인합니다.
    target, dpa = locate(offset)  # 오프셋을 대상 번호와 상대 주소로 나눕니다.
    print(f"{offset:#05x} -> {target}, {dpa:#05x}")  # 주소를 비교하기 쉽도록 16진수로 표시합니다.
```

```text
0x0ff -> 0, 0x0ff
0x100 -> 1, 0x000
0x200 -> 0, 0x100
0x350 -> 1, 0x150
```

## 운영체제가 보고하는 배치와 프로그램이 받은 메모리

CXL 장치가 보인다는 사실, CXL 메모리 영역이 활성화됐다는 사실, 그 영역이 시스템 RAM으로 온라인됐다는 사실을 따로 확인합니다. 지원되는 시스템에서는 CXL 영역이 DAX 장치로 노출되거나 페이지 할당기가 사용하는 시스템 RAM으로 들어갈 수 있습니다. 따라서 CXL 장치를 찾았다고 해서 일반 할당에 그 메모리가 이미 사용된다고 단정할 수 없습니다. [Linux CXL 드라이버의 region과 DAX](https://docs.kernel.org/driver-api/cxl/linux/cxl-driver.html#regions) · [Linux DAX 드라이버](https://docs.kernel.org/driver-api/cxl/linux/dax-driver.html)

다음은 현재 설정과 배치를 읽는 예입니다. `numa_maps`를 확인할 때는 본인이 실행한 시험 프로세스가 살아 있는 동안 해당 PID로 읽습니다.

```sh
cxl list --memdevs --idle  # 현재 CXL 메모리 장치와 비활성 장치를 조회합니다.
cxl list --decoders --targets  # 디코더와 연결된 하위 대상을 조회합니다.
cxl list --regions --targets  # 메모리 영역과 매핑된 대상을 조회합니다.
numactl --hardware  # OS가 인식한 NUMA 노드와 CPU·메모리 구성을 봅니다.
```

`cxl`의 영역 목록에 용량이 나와도 페이지 할당 결과는 별도로 확인합니다. `/proc/<PID>/numa_maps`에서 시험 버퍼가 포함된 매핑과 `N0=…`, `N2=…` 등의 페이지 수를 봅니다. 노드 번호의 의미는 장비에서 보고한 토폴로지와 대조합니다. 정책에 따라 초기 배치와 이후 이동이 달라질 수 있으므로 초기화 후와 측정 후를 각각 확인합니다. [cxl-list 공식 매뉴얼](https://pmem.io/ndctl/cxl/cxl-list.html) · [numactl 매뉴얼 원문](https://github.com/numactl/numactl/blob/master/numactl.8) · [Linux proc의 numa_maps](https://docs.kernel.org/filesystems/proc.html)

## 메모리의 지연과 대역폭을 구분해 보기

1. 같은 CPU를 사용해 같은 프로그램의 직접 연결 DDR 조건과 CXL 조건을 반복합니다. 노드 정책, 실제 페이지 배치, 작업 집합 크기, 페이지 크기, CPU 주파수와 동시 부하를 기록합니다.
2. 작업 집합을 캐시에 들어가는 크기와 마지막 수준 캐시(LLC)보다 큰 크기로 나눕니다. 먼저 데이터를 준비하는 시간과 읽는 시간을 구분합니다. 큰 작업 집합에서도 일부 접근은 캐시에 맞을 수 있으므로 가능하면 지원되는 캐시나 경로의 사건 지표를 함께 봅니다.
3. 지연을 볼 때는 다음 주소가 이전 읽기 결과에 의존하는 순회를 사용합니다. 대역폭은 독립 접근을 충분히 요청하는 별도 시험으로 정의합니다. 두 시험의 읽기 수, 바이트 수, 경과 시간, 반복 간 범위를 구분해 적습니다.
4. 예를 들어 128 MiB의 유효 데이터를 처리하는 가상 시험에서 8 ms면 15.625 GiB/s, 10 ms면 12.5 GiB/s입니다. 이 값은 프로그램이 처리한 유효 데이터량을 시간으로 나눈 값입니다. PCIe/CXL 링크의 실제 전송량은 프레이밍과 재전송 등으로 다를 수 있습니다.

한 노드에서 항상 잘 나오던 시험이 CXL 조건에서도 같은 속도로 보인다면 먼저 작은 작업 집합의 캐시 적중과 페이지 배치부터 확인합니다. 반대로 결과가 달라지면 경로 차이 외에 코어가 다른 곳에 배치됐는지, 페이지 크기가 달라졌는지, 동시에 다른 요청이 있었는지 대조합니다. 설정표의 거리 값이나 특정 벤치마크 하나를 실제 서비스의 응답 시간으로 읽지 않습니다.

## 오류는 주소 체계와 복구 결과를 함께 봅니다

장치가 보고한 미디어 오류에는 장치 주소인 DPA가 적힐 수 있고, OS가 묶은 메모리 영역의 오류 목록에는 영역 시작부터의 오프셋이 적힐 수 있습니다. 주소만 복사하면 어느 장치와 영역의 기록인지 헷갈립니다. 같은 시간 범위에서 장치 식별자, 영역과 디코더, 주소의 기준, 이벤트 종류, 처리한 결과를 함께 남깁니다. 오류 기록이 조회되지 않으면 장치 기능과 도구의 지원 여부도 확인합니다. [cxl-list의 미디어 오류 주소 설명](https://pmem.io/ndctl/cxl/cxl-list.html) · [Linux CXL 메모리 장치의 이벤트와 오류 기록](https://www.kernel.org/doc/html/next/driver-api/cxl/memory-devices.html)

Linux의 soft-offline은 예를 들어 정정되는 오류가 반복되는 페이지의 사용을 피하기 위한 OS 동작입니다. 일반 사용 중인 페이지라면 내용을 옮긴 뒤 오류 페이지를 사용하지 않게 할 수 있고, 페이지 유형과 정책에 따라 처리 방식과 영향이 달라집니다. 관찰할 때는 오류가 기록된 경우, 페이지 처리에 성공한 경우, 애플리케이션이 실제로 계속 동작한 경우를 각각 판정합니다. [Linux VM의 soft-offline 설명](https://docs.kernel.org/admin-guide/sysctl/vm.html#enable-soft-offline)

## English summary

A CXL Type 3 device uses CXL.io for discovery and management and CXL.mem for host access to device memory. Trace the physical address through the firmware-described window and HDM decoders, then verify operating-system exposure and actual NUMA placement. An offline interleave calculation and controlled latency-versus-bandwidth comparisons show how to interpret measurements and error records.
