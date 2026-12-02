# 컴퓨터 구조와 메모리 | Computer Architecture and Memory

[Post-Silicon 검증 목차](README.md)

검증 보드에서 데이터가 예상과 다를 때는 먼저 명령을 실행한 CPU, 데이터를 쓴 메모리, 결과를 읽은 장치를 확인합니다. 예를 들어 Ubuntu 호스트의 테스트 프로그램은 성공을 보고했는데 FPGA가 이전 값을 읽었다면, 주소 변환과 버퍼 소유권부터 확인할 수 있습니다. 이 글에서는 ALINX AX7015B의 Zynq 처리 시스템과 별도의 Ubuntu 호스트를 예로 사용합니다. 연결 방식과 주소 배치는 실제 보드 설계와 드라이버 설정에 따라 결정됩니다. [ALINX AX7015B 보드 소개](https://github.com/alinxalinx/AX7015B_2023.1)

## CPU, 명령어, 프로그램이 만나는 위치

| 용어 | 뜻 | 검증에 쓰이는 이유 |
| --- | --- | --- |
| 명령어 집합 구조(ISA) | 레지스터와 명령어, 예외와 메모리 접근 등 프로그램에 보이는 CPU의 동작 규칙입니다. | 같은 C 소스도 대상 ISA에 맞춰 컴파일해야 합니다. |
| 마이크로아키텍처 | 파이프라인, 캐시, 분기 예측 등 CPU가 ISA의 동작을 구현하는 구조입니다. | 같은 ISA를 쓰는 CPU도 캐시나 처리량이 달라 지연 시간이 다를 수 있습니다. |
| 응용 프로그램 이진 인터페이스(ABI) | 함수 인자를 전달하는 레지스터, 스택 정렬, 자료형의 크기 등 컴파일된 코드가 함께 동작하는 규칙입니다. | 대상 ISA가 같더라도 라이브러리와 프로그램의 ABI나 동적 로더가 맞아야 실행할 수 있습니다. |
| 프로그램 카운터와 레지스터 | 프로그램 카운터는 실행 위치를 추적합니다. 범용 레지스터는 연산에 사용하는 값과 주소 등을 임시로 보관합니다. | 장애 보고서에서 예외가 난 명령 위치, 레지스터, 해당 명령이 읽거나 쓴 주소의 관계를 확인할 수 있습니다. |

CPU는 명령을 가져와 해석하고, 레지스터나 메모리의 값으로 연산합니다. 파이프라인은 서로 다른 명령의 처리 단계를 겹쳐 실행합니다. 예를 들어 한 명령이 메모리 응답을 기다리는 동안, 하드웨어는 의존 관계와 ISA가 허용하는 범위에서 다른 일을 처리할 수 있습니다. 프로그램 실행 순서와 장치가 쓰기를 관찰하는 순서의 관계는 ISA의 메모리 모델과 드라이버의 접근 방식으로 확인합니다. [Intel 64 및 IA-32 개발자 매뉴얼](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html), [AMD Zynq 7000 TRM의 Cortex-A9](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Cortex-A9-Processors)

Zynq의 PS(Processing System)는 CPU와 메모리 컨트롤러 등이 들어 있는 고정 회로입니다. PL(Programmable Logic)은 합성한 회로를 넣는 FPGA 영역입니다. AX7015B의 PS에서 프로그램을 실행한다면 Cortex-A9에 맞는 AArch32 바이너리와 대상 Linux 환경의 ABI를 확인합니다. 별도의 Ubuntu 호스트가 x86-64라면 호스트 테스트 프로그램은 해당 ISA와 ABI를 대상으로 빌드합니다. Ubuntu는 운영체제 배포판이므로 호스트의 ISA는 실제 환경에서 확인할 항목입니다. 양쪽이 공유하는 메시지나 파일은 폭이 정해진 정수와 바이트 순서를 따로 정의해, 컴파일러의 구조체 배치나 포인터 크기에 의존하지 않도록 합니다. [AMD Zynq 7000 TRM의 Cortex-A9](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Cortex-A9-Processors), [Arm 32비트 프로시저 호출 표준 AAPCS32](https://github.com/ARM-software/abi-aa/blob/main/aapcs32/aapcs32.rst)

## 캐시가 빠른 이유와 검증에서 보이는 현상

시간 지역성은 방금 읽은 데이터를 곧 다시 읽는 성질입니다. 공간 지역성은 가까운 주소를 연이어 읽는 성질입니다. 캐시는 주소 주변의 연속 바이트를 캐시 라인 단위로 보관해 이 두 성질을 활용합니다. 배열을 처음부터 순서대로 읽으면 첫 원소를 가져올 때 읽어 온 라인의 나머지 바이트도 사용할 수 있습니다. 반대로 라인마다 한 바이트만 읽으면 한 번 가져온 라인에서 활용하는 데이터가 적어집니다.

| 위치 | Zynq 7000의 예 | 데이터를 볼 때 고려할 점 |
| --- | --- | --- |
| L1 캐시 | Cortex-A9 코어마다 명령 32 KiB와 데이터 32 KiB이며, 라인 크기는 32바이트입니다. | 명령과 데이터 접근의 경로를 구분합니다. |
| L2 캐시 | 공유 PL310의 용량은 512 KiB이며, 라인 크기는 32바이트입니다. | 코어의 L1에서 찾지 못한 데이터가 L2에 있을 수 있습니다. |
| DDR | CPU 또는 주변장치가 메모리 컨트롤러를 거쳐 접근할 수 있습니다. | 비일관 DMA 경로를 쓰면 CPU가 캐시에 남긴 변경 사항이 장치의 관찰 시점에 DDR에 반영되어 있는지 확인합니다. |

다른 CPU로 옮길 때는 라인 크기와 캐시 구성을 대상 문서에서 다시 확인합니다. 위 숫자는 Zynq 7000 TRM의 구성입니다. [AMD Zynq 7000 TRM v1.15의 L1 캐시](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Level-1-Caches), [AMD Zynq 7000 TRM v1.15의 L2 요약](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Summary)

Write-back 정책에서는 CPU가 캐시 라인을 수정한 뒤, 그 변경을 하위 계층에 나중에 반영할 수 있습니다. 하위 계층에 아직 반영하지 않은 라인을 dirty line이라고 합니다. 일상적인 메모리 읽기에서는 이런 차이를 캐시 시스템이 처리합니다. 장치가 직접 메모리를 읽거나 쓰는 DMA(Direct Memory Access)는 장치의 연결 경로와 메모리 속성에 따라 CPU 캐시의 변경을 자동으로 볼 수 있는지가 달라집니다. Zynq의 PL은 HP와 ACP 같은 별개의 PS 연결 경로를 사용하므로, 회로도나 블록 설계에서 실제 사용한 포트와 트랜잭션 속성을 함께 확인합니다. Linux에서는 그 하드웨어 구성을 반영하는 DMA API로 메모리 매핑과 동기화를 관리합니다. [AMD Zynq 7000 TRM의 PS–PL 인터페이스](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/PS-PL-Interfaces), [Linux DMA 매핑 가이드](https://docs.kernel.org/core-api/dma-api-howto.html)

캐시 일관성은 참여하는 주체들이 같은 메모리 위치의 쓰기를 어떻게 공유하는지에 관한 규칙입니다. 메모리 순서는 여러 위치의 읽기와 쓰기가 다른 주체에 어떤 순서로 보이는지에 관한 규칙입니다. DMA 완료는 장치가 전송을 끝냈음을 장치 명세가 정한 방식으로 확인하는 일입니다. 예를 들어 디스크립터의 길이 칸을 먼저 쓰고 유효 비트를 마지막에 공개하려면, 캐시 일관성이 있는 버퍼에서도 해당 순서를 보장해야 합니다. 이후 완료 상태를 따로 확인해야 버퍼를 언제 다시 써도 되는지 판단할 수 있습니다. [Linux 메모리 배리어 문서](https://docs.kernel.org/core-api/wrappers/memory-barriers.html), [Linux DMA 매핑 가이드](https://docs.kernel.org/core-api/dma-api-howto.html)

## 주소가 쓰이는 영역

```mermaid
flowchart LR
    U["CPU 프로그램의 가상 주소"] --> M["MMU · 주소 변환과 접근 권한"]
    M --> R["시스템 RAM · CPU 캐시 경로"]
    M --> I["장치 레지스터 · MMIO 매핑"]
    D["DMA 장치의 주소"] --> B["플랫폼 버스 · IOMMU가 있으면 별도 변환"]
    B --> R
```

그림은 주소가 해석되는 관계를 보여줍니다. 실제 칩에서 CPU 캐시와 버스가 놓이는 순서나 회로 배치를 생략했습니다. MMU(Memory Management Unit)는 가상 주소를 물리 주소로 변환하고 접근 권한도 확인합니다. TLB는 최근에 사용한 주소 변환 결과를 보관하는 캐시입니다. [Intel 개발자 매뉴얼 Volume 3A](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html), [Linux DMA 주소 모델](https://docs.kernel.org/core-api/dma-api-howto.html#cpu-and-dma-addresses)

| 주소 | 해석 주체 | 예 |
| --- | --- | --- |
| CPU 가상 주소 | CPU와 MMU | C 프로그램의 버퍼 포인터입니다. 같은 값이라도 서로 다른 프로세스의 주소 공간에서는 다른 메모리를 가리킬 수 있습니다. |
| CPU 물리 주소 | CPU의 시스템 메모리 맵 | RAM이나 MMIO에 배정된 물리 범위입니다. MMIO는 메모리 주소 범위를 통해 장치 레지스터에 접근하는 방식입니다. |
| DMA 주소 | 장치와 플랫폼의 버스 또는 IOMMU | DMA 디스크립터에 적는 버퍼 주소입니다. IOMMU가 있으면 장치 쪽 주소를 호스트 물리 주소로 바꿀 수 있습니다. |
| PL 내부의 AXI 주소 | 해당 설계의 AXI 인터커넥트와 슬레이브 | PS가 접근하는 PL 제어 레지스터나 PL DMA가 접근하는 메모리 범위입니다. |

별도 Ubuntu 호스트와 보드가 PCIe로 연결된 구성이라면, 호스트의 PCIe 자원과 보드 내부 AXI 주소는 각자의 주소 영역에서 해석됩니다. BAR(Base Address Register)는 PCIe 장치의 자원 창을 설정하는 레지스터입니다. 호스트에서 접근하는 BAR 창 안의 오프셋이 보드 쪽 어디로 갈지는 설계의 브리지와 주소 배치가 결정합니다. 포인터 값이나 보드 내부 주소가 우연히 호스트 자원 주소와 같더라도 각 범위의 연결은 설계와 드라이버 문서로 확인합니다. [Linux PCI 드라이버 작성 지침](https://docs.kernel.org/PCI/pci.html), [AMD Zynq 7000 TRM의 메모리 맵](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM/Memory-Map)

## 정렬과 바이트 순서

주소 정렬은 데이터가 시작하는 주소가 필요한 배수에 맞는지를 뜻합니다. 예를 들어 4바이트 값이 주소 `0x101C`에서 시작하면 4바이트 정렬에 맞습니다. `0x101E`에서 시작하면 맞지 않습니다. 비정렬 접근의 결과는 명령어, 메모리 속성, CPU에 따라 달라집니다. MMIO의 접근 폭과 정렬은 장치 레지스터 명세를 따릅니다. 파일이나 패킷의 바이트 배열을 정수로 해석할 때는 주소를 정수 포인터로 바꾸어 역참조하기보다 바이트를 조합하거나 적절한 변환 함수를 사용합니다. [Linux 비정렬 메모리 접근 문서](https://docs.kernel.org/core-api/unaligned-memory-access.html), [Linux 장치 I/O 접근 문서](https://docs.kernel.org/driver-api/device-io.html)

엔디언은 여러 바이트로 이루어진 값의 바이트 배치 규칙입니다. 값 `0x12345678`을 메모리의 낮은 주소부터 읽으면 리틀 엔디언에서는 `78 56 34 12`, 빅 엔디언에서는 `12 34 56 78`입니다. x86-64 호스트의 일반 메모리는 리틀 엔디언으로 해석합니다. 공유하는 메시지와 MMIO 레지스터의 바이트 순서는 각 프로토콜과 장치가 정합니다. [Intel 개발자 매뉴얼 Volume 1](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html), [Linux의 장치 I/O 접근 함수](https://docs.kernel.org/driver-api/device-io.html)

## 예제 · CPU는 새 값을 읽는데 장치는 이전 값을 읽는 경우

아래 주소와 값은 계산을 위한 가정입니다. 32바이트 라인이 `0x1000–0x101F`, `0x1020–0x103F`에 있고, 4바이트 버퍼가 `0x101E`에서 시작한다고 가정합니다. 이 버퍼가 차지하는 주소는 `0x101E–0x1021`입니다. 첫 라인에 2바이트, 둘째 라인에 2바이트가 놓입니다. 실제 버퍼는 플랫폼의 DMA 매핑 규칙에 맞춰 확보하고, 이 예처럼 주변 데이터와 캐시 라인을 공유하는 상황을 피합니다. [Linux DMA 매핑 가이드의 스트리밍 매핑 제약](https://docs.kernel.org/core-api/dma-api-howto.html)

| 시점 | CPU가 관찰하는 값 | 비일관 경로로 메모리를 읽는 장치가 관찰할 수 있는 값 |
| --- | --- | --- |
| 시작 | 7 | 7 |
| CPU가 42를 저장했고 변경된 라인이 아직 캐시에 남아 있습니다. | 42 | 아직 반영되지 않은 바이트가 포함된 이전 값 7 |
| 드라이버가 DMA 방향에 맞게 두 라인을 포함하는 버퍼를 장치에 넘기고, 소유권과 시작 순서를 지킵니다. | 장치 소유 구간이 끝날 때까지 버퍼 수정을 기다립니다. | 전송을 시작한 장치는 새 값 42를 읽을 수 있습니다. |

장치가 반대로 결과를 쓰는 경우에는 완료를 확인하고 DMA API가 정한 방식으로 CPU에 소유권을 돌린 뒤 값을 읽습니다. 이 예를 실제로 진단할 때는 CPU가 읽은 내용, 장치가 보고한 전송 완료, 장치가 관찰한 결과를 각각 남깁니다. 데이터가 특정 길이나 시작 주소에서만 어긋나면 라인 경계와 전송 폭을 나눠 확인합니다. [Linux DMA 매핑 가이드의 재사용과 동기화](https://docs.kernel.org/core-api/dma-api-howto.html)

## 설명 연습

1. C 버퍼 포인터를 DMA 주소로 그대로 써도 됩니까? CPU 가상 주소와 장치 주소의 해석 기준이 다릅니다. Linux 드라이버는 DMA API가 반환한 주소를 쓰고, 그 주소의 폭과 매핑 성공 여부를 확인합니다.
2. 캐시 일관성이 있는 버퍼에서 왜 순서를 신경 써야 합니까? 각 필드의 값이 공유되더라도 장치가 길이보다 유효 비트를 먼저 보면 덜 채워진 디스크립터를 처리할 수 있습니다. 데이터 준비와 소유권 공개 사이에 장치 명세와 드라이버 지침이 정한 순서 보장을 둡니다.
3. 같은 C 코드를 보드와 호스트에서 실행할 때 무엇을 확인합니까? 실행 파일은 각 CPU의 ISA와 ABI에 맞추고, 서로 교환하는 데이터는 명시적인 폭, 바이트 순서, 필드 위치를 정합니다. 캐시 라인 크기와 DMA 일관성은 각각의 장비 문서에서 확인합니다.

## English summary

This chapter follows a data transfer through a CPU cache, a system memory map, and a DMA device. It explains why an AArch32 target and an x86-64 host can share a protocol while building separate binaries, and distinguishes address translation, cache coherence, memory ordering, and completion.
