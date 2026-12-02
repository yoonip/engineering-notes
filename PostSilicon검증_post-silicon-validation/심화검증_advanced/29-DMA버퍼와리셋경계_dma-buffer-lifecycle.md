# DMA 버퍼의 수명과 리셋 경계 | DMA Buffer Lifecycle Across Reset

[학습 목차](../README.md) · [SoC와 인터페이스](../기초와실무_core/05-SoC와인터페이스_soc-and-interfaces.md) · [PCIe·DMA·캐시와 데이터 가시성](../04-PCIe와DMA및캐시_pcie-dma-cache.md)

호스트가 데이터 요청의 마감 시간을 넘겼습니다. 타임아웃을 결과로 반환할 수는 있지만, 그 순간 장치가 버퍼에 쓰기를 멈췄는지는 별도입니다. 이를 확인하기 전에 슬롯이나 메모리를 다음 요청에 넘기면 늦은 알림을 새 요청의 응답으로 세거나, 이전 데이터가 새 요청의 버퍼에 남을 수 있습니다. DMA 검증은 요청의 판정과 매핑·버퍼의 수명을 함께 추적합니다.

## 디스크립터 주소가 가리키는 곳

CPU가 버퍼를 가리키는 가상 주소, 메모리의 물리 주소, 장치에 주는 DMA 주소를 구분합니다. Linux의 `dma_map_single()`은 장치와 버퍼를 매핑하고 `dma_addr_t`에 담을 DMA 주소를 반환합니다. 변환형 IOMMU를 쓰는 경로에서는 주소와 접근 범위를 IOMMU가 매핑합니다. 플랫폼이 직접 매핑하거나 바운스 버퍼를 사용하는 경로도 있으므로, 드라이버는 CPU 주소로 DMA 주소를 계산하기보다 성공한 DMA API 결과를 사용합니다. `dma_mapping_error()`에서 실패가 확인되면 장치에 작업을 제출하지 않습니다. [Linux DMA 매핑 지침의 CPU와 DMA 주소](https://docs.kernel.org/core-api/dma-api-howto.html#cpu-and-dma-addresses) · [Linux DMA API와 매핑 오류](https://docs.kernel.org/core-api/dma-api.html)

```mermaid
flowchart LR
  C["CPU 가상 주소<br/>소프트웨어가 버퍼에 접근"] --> M["시스템이 관리하는 물리 메모리"]
  D["디스크립터의 DMA 주소<br/>장치가 버퍼에 접근"] --> I["플랫폼의 DMA 주소 변환<br/>IOMMU가 있는 경우 해당 매핑"]
  I --> M
```

DMA 주소의 사용 범위는 장치, 방향, 크기, 매핑의 유효 기간으로 결정됩니다. 재시작 전과 후의 주소 숫자가 같아도 같은 매핑이나 요청이라고 볼 수 없습니다. 산포-수집(scatter-gather) 매핑에서는 매핑 후 장치에 전달하는 DMA 구간 수와 해제·동기화 API에 넘기는 원본 항목 수가 다를 수 있습니다. 원본 항목 수, 매핑 결과, 주소와 길이, 장치 식별자, 매핑 시작과 종료 시각을 로그에서 연결합니다. [Linux DMA 매핑 지침의 scatterlist와 streaming mappings](https://docs.kernel.org/core-api/dma-api-howto.html)

## 버퍼를 언제 누가 읽을 수 있는가

| 선택 | 의미와 흔한 예 | 드라이버가 살필 것 |
| --- | --- | --- |
| `DMA_TO_DEVICE` | CPU가 만든 데이터를 장치가 읽습니다. 송신 버퍼가 예입니다. | 준비가 끝난 데이터만 장치에 넘기고, 장치가 소유한 동안 CPU가 덮어쓰지 않게 합니다. |
| `DMA_FROM_DEVICE` | 장치가 쓴 데이터를 CPU가 읽습니다. 수신 버퍼가 예입니다. | 장치의 사용이 끝났음을 확인한 뒤 API 계약에 맞춰 CPU가 읽도록 동기화합니다. |
| `DMA_BIDIRECTIONAL` | 장치가 같은 매핑의 데이터를 읽고 쓰는 경우입니다. | 읽기·쓰기 양쪽을 전제로, 재사용 때에도 같은 방향과 소유권 규칙을 지킵니다. |
| 스트리밍 매핑 | 데이터 버퍼는 `dma_map_single()` 등의 매핑으로 장치에 넘깁니다. | 한 번만 쓰는 경우 완료 뒤 해제합니다. 매핑을 유지하며 CPU가 중간에 접근한다면 `dma_sync_*_for_cpu()`와 `dma_sync_*_for_device()`를 넘기는 방향에 맞게 사용합니다. |
| 일관 DMA 매핑 | `dma_alloc_coherent()`로 CPU·장치가 공유하는 제어 영역을 얻습니다. | 주소와 길이를 쓴 뒤 소유권 플래그를 공개하는 순서, 장치가 더 접근하지 않는 시점을 따로 보장합니다. |

일관 매핑은 양쪽이 일관된 데이터를 볼 수 있게 하는 계약입니다. 필드가 공개되는 순서와 버퍼를 덮어써도 되는 시점은 장치 인터페이스와 배리어 규칙으로 정합니다. 스트리밍 매핑의 동기화와 완료 원인 확인도 서로 다른 관측입니다. 예를 들어 IRQ는 인터럽트가 도착했다는 뜻입니다. 특정 요청의 수신 수량과 성공 여부는 해당 큐의 완료 항목과 장치 계약을 확인합니다. [Linux DMA 매핑 종류와 방향](https://docs.kernel.org/core-api/dma-api-howto.html) · [Linux 메모리 배리어의 DMA 순서 설명](https://docs.kernel.org/core-api/wrappers/memory-barriers.html)

## 완료와 해제 사이의 경계

| 관측 | 확인할 수 있는 것 | 추가 확인 |
| --- | --- | --- |
| 장치 시작 알림(doorbell)에 쓴 MMIO 접근이 반환됩니다. | 소프트웨어가 알림 접근을 수행했습니다. | PCI의 게시 쓰기(posted write)는 따로 다뤄야 합니다. 장치 명세가 정한 확인 지점에서 도착 여부를 확인합니다. |
| 장치가 완료 큐에 항목을 남깁니다. | 장치가 정의한 단계에 도달했음을 상태·길이·요청 ID로 알 수 있습니다. | 실제 전송 완료를 보장하는 상태인지와 수신 버퍼의 CPU 가시성을 확인합니다. |
| 호스트 요청이 타임아웃으로 끝납니다. | 상위 계층이 마감 안에 유효한 완료를 받지 못했습니다. | 엔진 정지, DMA 접근 종료, 완료 콜백 정리를 확인합니다. |
| 계약에 따라 DMA가 멈추고 콜백도 정리됩니다. | 정리된 요청이 이전 버퍼나 결과 상태를 다시 참조하지 않아야 합니다. | 정지의 범위와 남아 있는 큐, 매핑 해제와 재사용의 순서를 기록합니다. |

MMIO 게시 쓰기의 전달을 확인하는 절차가 있더라도 DMA 전송 완료와는 다른 관측입니다. 더구나 PCI 오류 복구 중에는 드라이버가 장치에 접근할 수 있는 시점이 단계별로 달라집니다. 예를 들어 Linux의 PCI 복구 흐름에서 `mmio_enabled()`가 호출되는 때에는 보통 DMA까지 다시 활성화되지 않습니다. 플랫폼과 드라이버가 정한 복구 경로를 이용합니다. [Linux 장치 I/O의 PCI 게시 쓰기](https://docs.kernel.org/driver-api/device-io.html) · [Linux PCI 오류 복구](https://docs.kernel.org/PCI/pci-error-recovery.html)

```mermaid
flowchart TD
  A["타임아웃 또는 리셋 요청"] --> B["새 제출 차단 · 기존 요청 상태 기록"]
  B --> C["장치·버스가 보장하는 DMA 정지와 후속 처리 종료 확인"]
  C --> D{"장치와 콜백의 접근 종료가 확인됐나요?"}
  D -->|확인| E["이전 매핑 해제 · 버퍼 반환"]
  E --> F["새 세대의 큐 준비 · 요청 재개"]
  D -->|확인되지 않음| G["버퍼 재사용 보류 · 장치 복구 경로로 전환"]
```

DMA 엔진 상태와 소프트웨어 콜백은 별도로 판정합니다. 예를 들어 Linux DMAengine 클라이언트 API에서 `dmaengine_terminate_async()`가 돌아왔다고 해서 메모리와 콜백 자원을 바로 해제할 수 있는 것은 아닙니다. 그 API의 계약에서는 자원을 해제하기 전에 `dmaengine_synchronize()`로 정지와 콜백 종료를 확인합니다. 이 예는 해당 DMAengine API의 규칙입니다. PCIe 장치의 자체 엔진이나 다른 서브시스템에는 그 장치가 제공하는 정지·완료 규칙을 적용합니다. [Linux DMAengine 제출과 종료](https://docs.kernel.org/driver-api/dmaengine/client.html) · [Linux PCI 장치 종료](https://docs.kernel.org/PCI/pci.html#pci-device-shutdown)

## 링 세대로 늦게 들어온 완료 구분하기

리셋 후 링의 첫 슬롯을 다시 0으로 사용하면 슬롯 번호만 비교하는 코드가 이전 완료를 새 요청의 결과로 오인할 수 있습니다. 완료 항목에서 요청의 세대(epoch)와 식별자를 확인할 수 있다면 두 값을 함께 비교합니다. 세대 7의 요청 0과 세대 8의 요청 0은 서로 다른 요청입니다. 장치나 드라이버가 원래 요청과 연결할 수 있도록 완료 경로에 식별자가 실제로 남아 있어야 합니다. 늦게 도착한 항목에 현재 세대를 붙이면 초기부터 정보가 사라집니다. 하드웨어가 식별자를 제공하지 않는다면 정지 확인과 큐 분리 등 문서화된 수명 규칙으로 완료 경로를 구분합니다.

완료의 세대가 맞아도 내용이 맞는지는 별도입니다. 세대 정보로 오래된 알림을 걸러낼 수 있지만, 이전 장치 쓰기가 새 요청의 버퍼에 영향을 주지 않는다는 보장은 매핑 수명에서 확인합니다. 예상 바이트를 장치 결과에서 역으로 고르지 않고, 요청 정보와 데이터 계약에서 정한 패턴을 독립적으로 준비합니다.

### 연습 · 같은 번호로 도착한 서로 다른 완료

아래 고정 입력 예제로 요청 식별자·길이·데이터를 어떤 순서로 비교하는지 확인합니다. 세대 7에 사용한 패턴은 `13 57 9b df`, 새로 실행할 세대 8의 예상 패턴은 `24 68 ac e0`입니다. 이 예제의 세대 번호는 감소하거나 순환하지 않는다고 가정합니다.

```python
previous = bytes.fromhex("13 57 9b df")  # 이전 세대에 준 기준 바이트를 만듭니다.
expected = bytes.fromhex("24 68 ac e0")  # 새 요청의 기준 바이트를 장치 출력과 별도로 마련합니다.
current = (8, 0)  # 새 요청의 세대와 요청 번호입니다.

def classify(key, data):  # 완료 항목의 식별자와 관측 데이터를 받습니다.
    if key[0] < current[0]:  # 완료 항목이 이전 세대에서 나왔는지 확인합니다.
        return "STALE_NOTICE"  # 현재 세대에 도착한 이전 세대의 완료입니다.
    if key != current:  # 새 세대라도 전체 식별자가 일치하는지 확인합니다.
        return "UNMATCHED_REQUEST"  # 현재 기다리는 요청에 해당하지 않습니다.
    if len(data) != len(expected):  # 먼저 관측한 길이가 요청과 맞는지 확인합니다.
        return "LENGTH_MISMATCH"  # 일부만 받았다면 데이터 비교와 구분해 기록합니다.
    return "PASS" if data == expected else "DATA_MISMATCH"  # 길이가 같으면 모든 바이트를 비교합니다.

print(classify((7, 0), previous))  # 같은 번호를 쓴 이전 세대의 완료입니다.
print(classify((8, 1), expected))  # 같은 세대에서 기다리지 않는 요청 번호입니다.
print(classify((8, 0), previous))  # 새 완료에 이전 패턴이 남은 경우입니다.
print(classify((8, 0), expected[:3]))  # 새 요청에서 끝의 한 바이트가 빠졌습니다.
print(classify((8, 0), expected))  # 식별자와 길이, 데이터가 모두 맞습니다.
```

```text
STALE_NOTICE
UNMATCHED_REQUEST
DATA_MISMATCH
LENGTH_MISMATCH
PASS
```

| 실제 증상 | 먼저 모을 관측 | 판단의 범위 |
| --- | --- | --- |
| 복구 직후 예전 요청 ID가 나타납니다. | 세대, 큐 ID, 완료 순번과 IRQ·콜백 시각 | 늦은 완료 경로의 존재를 보여 줍니다. 데이터가 실제로 어디에 쓰였는지는 별도로 봅니다. |
| 새 요청에서 이전 패턴이 보입니다. | 매핑 수명, 정지 확인 시각, 바이트 차이 위치, CPU 측 소유권 전환 | 늦은 쓰기, 수신 동기화 누락, 잘못된 주소·길이 등 가설을 구분합니다. |
| IOMMU 오류가 함께 기록됩니다. | 해당 장치와 시각, 기록된 주소 범위와 매핑 상태 | 정리된 주소의 접근, 방향·권한 또는 범위 오류 등을 구분할 단서입니다. 플랫폼별로 보고 범위를 확인합니다. |

같은 오류를 좁힐 때 먼저 시험용 버퍼의 재사용을 늦추고 데이터·알림이 각각 언제 나타나는지 관찰합니다. 그다음 매핑·정지·동기화·세대 일치 중 하나만 바꾸어 어느 증상이 달라졌는지 비교합니다. 가상 완료 시험과 실제 장치에서 관측한 기록은 각각 어떤 가설을 확인했는지 나누어 적습니다. [시간 초과 뒤 늦은 쓰기와 재시도 사례](../../설계와검증사례_engineering-cases/시간초과뒤늦은쓰기와재시도_block-io-timeout-retry.md)

## English summary

A request timeout, a posted MMIO write, and device DMA completion are different events. Track the DMA mapping and buffer until the device and callbacks can no longer use them. An offline completion table uses request epochs, lengths, and known byte patterns to separate a stale notice from an incorrect payload.
