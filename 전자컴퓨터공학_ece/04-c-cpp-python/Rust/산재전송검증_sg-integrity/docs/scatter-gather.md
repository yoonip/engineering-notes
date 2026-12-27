# Scatter-Gather: 논리적 데이터 스트림과 DMA 주소 분할

[실행 코드](../src/sg.rs) · [테스트](../tests/sg.rs) · [검증 결과](../VALIDATION.md)

## 1. 문제의 원인

CPU의 virtual address, physical address 및 장치가 사용하는 dma_addr_t는 같은 개념이 아닙니다. Linux에서 scatterlist를 DMA API로 매핑하면 장치에 전달할 DMA segment를 얻습니다. 여러 segment는 논리적 순서대로 처리되지만 주소가 오름차순일 필요는 없습니다. 엔진이 허용하는 디스크립터의 최대 길이, 정렬, 주소 마스크, boundary를 추가로 만족해야 할 수 있습니다.

이 예제는 매핑이 끝난 segment를 입력으로 받습니다. 실제 Linux dma_map_sg 호출은 수행하지 않으며 segment merge나 실제 IOMMU를 모델링하지 않습니다.

## 2. 디스크립터 생성 알고리즘

| 입력 정책 | 의미 |
|---|---|
| max_bytes | 디스크립터가 담을 수 있는 최대 바이트 |
| boundary | 하나의 디스크립터가 넘지 않아야 하는 2의 거듭제곱 경계 |
| alignment | 주소와 길이에 적용한 이 실습의 정렬 계약 |
| dma_mask | 장치가 접근할 수 있다고 가정한 최대 연속 주소 |
| max_descriptors | 계획 결과의 개수 제한 |

세그먼트의 마지막 바이트는 address+len-1로 계산합니다. checked_add로 overflow를 확인하고 dma_mask 이내인지 검사합니다. 반열린 exclusive end를 u64로 저장하지 않으므로 마지막 바이트가 u64::MAX인 경우도 표현할 수 있습니다.

```rust
let address = s.address + consumed;
let until_boundary = policy.boundary - address % policy.boundary;
let n = (s.len - consumed)
    .min(u64::from(policy.max_bytes))
    .min(until_boundary);
```

remaining, max_bytes, 현재 경계까지의 거리 중 작은 값을 선택합니다. 정책과 입력의 정렬을 사전에 검사했으므로 n은 양수이며 정렬 조건을 만족합니다. 한 세그먼트가 끝나면 다음 세그먼트로 넘어갑니다. logical_offset은 물리 주소 순서가 아니라 원래 입력 순서대로 누적됩니다.

독립적인 verify 함수는 greedy 분할 길이를 그대로 복제하지 않고, 각 descriptor가 원본 segment의 다음 바이트부터 시작하는지, 중복 또는 누락 없이 정확히 이어지는지, boundary와 mask를 만족하는지 검사합니다. 더 잘게 분할한 유효한 계획도 허용합니다.

## 3. 실행 사례

```text
Input: 0x1ff0:48, 0x1000:4
max_bytes=1024, boundary=4096, alignment=4

Logical [0,16)   -> DMA 0x1ff0..0x1fff
Logical [16,48)  -> DMA 0x2000..0x201f
Logical [48,52)  -> DMA 0x1000..0x1003
```

첫 구간은 0x2000의 경계를 통과하므로 16바이트와 32바이트로 분리합니다. 다음 입력 주소는 작아지더라도 논리적 데이터 순서를 유지합니다.

- 길이 2052바이트는 최대 1024바이트 제한에서 1024+1024+4로 분할됩니다.
- 32비트 DMA mask에서 0xfffffffc부터 8바이트는 범위를 초과합니다.
- overlapping DMA interval, 0길이, 정렬 불일치, descriptor 개수 초과는 거절합니다.
- 잘못된 후보의 마지막 descriptor 누락, 중복 주소, logical offset 오류 및 경계 횡단도 독립 검사에서 거절합니다.

16,384개 작은 주소/길이/경계/최대 길이 조합에서는 모든 descriptor를 다시 바이트 주소 배열로 펼쳐 원래 입력과 정확히 비교했습니다.

## 4. 실제 Linux에서 추가할 사항

Linux dma_map_sg의 반환 segment count는 원본 nents와 다를 수 있으며 장치용 sg_dma_address 및 sg_dma_len을 사용해야 합니다. 해제 시에는 API가 요구하는 원본 nents를 전달합니다. DMA 매핑 실패, cache direction, 실제 descriptor layout, endianness, device-specific length field, doorbell ordering, completion 및 reset quiesce는 별도 계약입니다. 주소가 겹치는 구간을 거절하는 것도 이 독점 버퍼 모델의 정책이며 모든 실제 장치가 동일 정책을 사용하는 것은 아닙니다.

참고: [Linux Dynamic DMA mapping Guide](https://docs.kernel.org/core-api/dma-api-howto.html)의 scatterlist 설명, [Linux DMA API](https://docs.kernel.org/core-api/dma-api.html).
