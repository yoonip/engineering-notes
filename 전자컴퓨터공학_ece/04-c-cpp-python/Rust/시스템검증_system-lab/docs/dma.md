# DMA 디스크립터 큐: 경계 검사, 완료, reset과 epoch

[실행 코드](../src/dma.rs) · [검사 코드](../tests/dma.rs)

## 1. 문제와 모델 계약

호스트가 전송 요청을 제출하고 장치가 완료를 전달하는 경로를 축소한 소프트웨어 큐입니다. 이 모델은 FIFO 완료 순서를 요구하며, 동일 큐에 있는 활성 바이트 범위의 중첩을 금지합니다. 실제 장치에서 out-of-order 완료가 허용되는 경우 해당 정책을 바꾸어야 합니다.

```mermaid
stateDiagram-v2
    [*] --> Free
    Free --> Pending: submit valid descriptor
    Pending --> Free: matching completion
    Pending --> Free: model reset/cancel
```

Descriptor의 address는 값 모델이며 실제 매핑된 주소가 아닙니다. Ticket은 epoch와 serial로 구성됩니다. 동일 Queue 인스턴스 안에서만 유일성 계약을 갖습니다. 별도로 생성한 Queue끼리 티켓이 동일할 수 있습니다.

## 2. 제출과 완료의 핵심 검사

| 코드 경로 | 상태 변경 전 확인 |
|---|---|
| Queue::new | 양수 크기/큐 용량, 2의 거듭제곱 정렬, end overflow |
| submit | 길이 0, 정렬, 허용 주소 범위, 큐 용량, 중첩 |
| ticket 생성 | serial 증가의 오버플로를 검사한 뒤 삽입 |
| complete | epoch 일치, FIFO 첫 티켓 일치, bytes ≤ 요청 길이 |
| 성공 완료 | bytes가 요청 길이와 같아야 함 |
| 실패 완료 | 0 또는 부분 완료 허용 |
| reset | epoch 증가 성공 후 모든 pending 취소 및 serial 초기화 |

거절된 submit/complete는 pending 큐의 개수나 순서를 변경하지 않습니다. active 구간은 [address,address+length)이고 두 구간이 겹치는 조건은 각각의 시작이 상대 끝보다 작은 것입니다. 검사에서 주소가 이미 유효하므로 저장된 descriptor의 끝 계산도 그 전제를 사용합니다.

## 3. 재현 사례

예제 1: 용량 2인 큐에 A와 B를 제출한 뒤 C는 Full입니다. B가 A보다 먼저 완료되면 OutOfOrder입니다. A 완료 후 C를 제출하면 A의 재전송 완료는 Stale입니다.

예제 2: 주소 0x1000에 길이 128을 제출하면 [0x1000,0x1080)이 활성입니다. 0x1040 길이 64는 중첩으로 거절합니다. A가 완료된 이후 같은 구간을 새 티켓으로 사용할 수 있습니다.

예제 3: reset 전에 (epoch=0, serial=0) 요청이 있고 reset 후 (epoch=1, serial=0) 요청이 생성되어도 오래된 요청의 완료는 새 요청을 소비할 수 없습니다. epoch가 다른지를 먼저 검사합니다.

예제 4: 3가지 명령 submit/complete/reset을 7개 순서로 구성하는 3^7=2,187개 경우를 독립 Vec 기준 모델과 비교했습니다. 각 경우의 큐 개수, 성공한 완료와 reset에서 반환되는 descriptor를 비교했습니다. 이 검사는 전체 입력 범위나 모든 경쟁 실행의 증명이 아닙니다.

## 4. 실제 DMA에 적용할 때의 차이

실제 장치의 DMA API에서는 버퍼의 소유권뿐 아니라 cache clean/invalidate, dma_map/dma_unmap 계열 API, coherent/non-coherent 메모리, IOMMU, descriptor memory ordering, MMIO doorbell, IRQ 동기화, reset quiesce가 필요합니다. 이 모델의 reset은 논리적 취소일 뿐 실제 장치가 쓰기를 중단했다는 뜻이 아닙니다. 실제로 장치가 quiesce하기 전에 메모리를 회수하면 안 됩니다.

[별도 Loom 모델](../../동시성검증_loom/README.md)은 CPU-side reset/완료 경합의 작은 동시성 모델을 다룹니다. 실제 DMA 하드웨어 메모리 모델과 구별합니다.
