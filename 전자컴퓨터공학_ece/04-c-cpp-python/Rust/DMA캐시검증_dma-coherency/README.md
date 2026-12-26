# Rust Non-coherent DMA 캐시 소유권 검증 모델

[전체 Rust 과정](../README.md) · [실제 실행 기록](VALIDATION.md) · [모델 코드](src/lib.rs) · [검사 코드](tests/coherency.rs)

## 1. 왜 DMA가 정상 완료되었는데 값이 다를 수 있는가

CPU가 읽고 쓴 값은 write-back cache에 남을 수 있습니다. 장치가 CPU cache와 일관성을 유지하지 않는 시스템에서는 장치가 관측하는 backing memory와 CPU가 관측하는 cache line의 값이 서로 다를 수 있습니다. DMA 완료 알림 자체로는 CPU가 최신 데이터를 읽는지 보장하지 않습니다.

이 실습은 실제 캐시 유지보수 명령을 실행하는 대신, backing memory와 CPU의 cache를 분리한 결정적 소프트웨어 모형을 구현합니다. 값은 64바이트, 16바이트 cache line 4개입니다. 16바이트는 실습 파라미터이지 ARM/Zynq/실제 CPU의 cache-line 크기가 아닙니다.

```text
CPU write/read <--> write-back cache line (valid, dirty, 16 bytes)
                            |
                      clean / invalidate
                            |
                     backing memory
                            ^
                            |
                       device DMA model
```

Cache eviction, speculative fill, 다중 CPU, IOMMU, AXI ordering, 실제 장치와 인터럽트는 포함하지 않습니다.

## 2. 실패 원인을 분리하는 세 실험

### 2.1 CPU가 dirty line을 clean하지 않은 경우

| 단계 | CPU cache byte 0 | backing byte 0 | 장치 관측 |
|---|---|---|---|
| 초기 | invalid | 0x00 | 0x00 |
| CPU write 0x5a | 0x5a, dirty | 0x00 | 0x00 (오래된 값) |
| clean | 0x5a, clean | 0x5a | 0x5a |

장치가 요청을 정상 처리해도 쓰기 데이터가 backing에 반영되지 않았으면 잘못된 값을 읽을 수 있습니다. missing_clean_has_stale_device_bytes가 이 조건을 검사합니다.

### 2.2 장치 쓰기 후 CPU가 invalidate하지 않은 경우

| 단계 | CPU cache | backing | CPU 관측 |
|---|---|---|---|
| CPU read로 line fill | 0x00, valid | 0x00 | 0x00 |
| Device write | 0x00, valid | 0xa5 | 0x00 (오래된 값) |
| invalidate 후 read | 0xa5로 fill | 0xa5 | 0xa5 |

Invalidate는 오래된 cache line을 무효화해 다음 read가 backing의 값을 가져오도록 합니다. 이 모형은 dirty invalidate를 허용하지 않습니다. 실제 플랫폼의 invalidate/clean 규약은 별도로 확인해야 합니다.

### 2.3 Cache-line 공유와 write-back에 의한 데이터 손실

CPU가 byte 0에 0x11을 기록해 전체 line을 dirty로 만들고, 장치가 같은 line의 byte 1에 0x22를 씁니다. 이때 CPU의 오래된 line 전체를 backing으로 clean하면 CPU가 건드리지 않은 byte 1의 장치 결과도 0으로 덮일 수 있습니다.

```text
before clean:
CPU cache [11,00,...] (dirty)
backing   [00,22,...]

after whole-line write-back:
backing   [11,00,...]  <-- device byte 1 was overwritten
```

이 모형의 false_sharing_writeback_overwrites_device_byte 테스트에서 실제로 확인합니다. 개별 바이트의 소유권만 분리하는 것으로는 line 단위 write-back 간섭을 막지 못할 수 있습니다.

## 3. 원시 모형에서 소유권 기반 관리 모형으로

RawMemory는 CPU와 Device 접근 및 cache 연산을 노출하여 결함 조건을 재현합니다. Managed는 그 위에 single-active-buffer 상태와 whole-cache-line 범위를 둡니다.

| 동작 | 조건 및 처리 |
|---|---|
| begin | 범위/정렬/중복 active 검사, dirty line clean |
| ToDevice | 장치는 읽기만 허용, CPU의 active range 접근 금지 |
| FromDevice | 장치는 쓰기만 허용, begin 시 clean 후 invalidate |
| Bidirectional | 장치 읽기·쓰기 허용, begin 시 clean 후 invalidate |
| active | CPU는 겹치지 않는 다른 line 접근 가능 |
| finish | FromDevice/Bidirectional line invalidate, CPU 소유권 복귀 |

이 순서는 모형의 규칙이며 Linux DMA API가 항상 해당 하드웨어 명령들을 이 순서로 실행한다는 뜻은 아닙니다. begin 시 전체 line clean으로 부분 장치 쓰기 전의 다른 바이트를 보존하는 교육용 설계입니다.

```mermaid
stateDiagram-v2
    [*] --> CPU
    CPU --> Device: begin valid range and direction
    Device --> Device: allowed read/write
    Device --> CPU: finish after logical quiescence
```

실제 장치의 완료/정지 여부는 별도의 조건입니다. CPU와 장치가 동시에 같은 memory에 접근하는 것을 이 소프트웨어 모형이 물리적으로 방지하지는 않습니다.

## 4. 테스트 설계

| 검사 | 중요한 경계 또는 독립 비교 |
|---|---|
| Clean 누락 | CPU write 후 device stale read, 수정 후 정상 |
| Invalidate 누락 | device write 후 CPU stale read, 수정 후 정상 |
| 같은 line 공유 | write-back으로 장치 바이트가 사라짐 |
| Dirty invalidate | 거절 후 기존 CPU 값 보존 |
| ToDevice | 방향 및 active range CPU 접근 거절 |
| FromDevice | 완료 후 최신 데이터와 다른 line 보존 |
| Bidirectional | 부분 쓰기에서 주변 바이트 보존 |
| Invalid range | 길이 0, 미정렬, 끝 초과, usize overflow |
| Two-line ownership | 경계 교차 거절, 외부 line 독립 접근 |
| 독립 배열 비교 | 256개 byte pattern × 16개 위치 = 4096개 경우 |

마지막 비교는 실제 managed 모델과 단순 byte array reference의 결과를 비교합니다. 모든 하드웨어 cache 동작이나 임의 동시성 순서를 증명하지는 않습니다.

## 5. 실행

```bash
cargo test --offline
cargo test --offline --release
cargo clippy --offline --all-targets -- -D warnings
cargo run --offline --release --quiet
```

```text
MISSING_CLEAN_STALE_DETECTED
MISSING_INVALIDATE_STALE_DETECTED
MANAGED_DMA_MODEL_PASS
```

## 6. Linux 드라이버에 연결할 때

Linux의 streaming DMA에서는 장치와 CPU가 번갈아 접근할 때 mapping direction에 맞는 DMA API와 소유권 규약을 사용합니다. dma_map_single의 실패를 검사하고, 필요에 따라 dma_sync_single_for_cpu 및 dma_sync_single_for_device를 사용하며, 실제 DMA가 종료된 후 unmap해야 합니다. Scatter-gather는 입력 nents와 매핑 결과의 segment count를 구분합니다. 장치가 메모리를 수정할 수 있는 방향을 선언하고, 별도 영역이 같은 cache line을 공유하지 않도록 주의합니다.

실제 드라이버에서는 dma_addr_t와 CPU virtual/physical address의 의미, IOMMU mapping, 장치 DMA mask, descriptor 및 doorbell memory ordering을 모두 검토해야 합니다. CPU atomic fence, volatile, Rust ownership만으로 device coherency가 해결되는 것은 아닙니다. 이 프로젝트는 Linux DMA API를 직접 호출하거나 임의 주소에 접근하지 않습니다.

- [Linux DMA mapping guide](https://docs.kernel.org/core-api/dma-api-howto.html)
- [Linux DMA API](https://docs.kernel.org/core-api/dma-api.html)

## English

A sequential, explicit non-coherent write-back cache model illustrates stale device reads, stale CPU reads and cache-line write-back interference. The managed API models direction, aligned ownership transfer and completion, with independent byte-array comparisons. The tests validate software model behavior only, not actual hardware cache maintenance, DMA transfers or physical silicon.
