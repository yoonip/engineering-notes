# 294. Transaction Identity & Epoch — ID 재사용과 reset 이후 구분

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

transaction을 정확히 추적하려면 request ID와 completion ID뿐 아니라 해당 요청이 속한 connection/session 또는 reset epoch를 구분해야 한다. 재사용 가능한 작은 ID 공간에서는 늦은 응답과 새 요청이 충돌할 수 있다.

## 2. 내부 구조와 동작

```text
Allocate (epoch, ID) → Submit request → Match completion → Reclaim ID → Advance epoch on reset/reinitialize
```

- request ID/tag는 outstanding entry에 연결되며 ID reuse 시점은 protocol과 lifecycle 규칙을 따라야 한다. 단순 modulo 증가가 항상 안전한 것은 아니다.
- reset, timeout 또는 cancel 뒤 이전 transaction의 late completion이 도착할 수 있는 범위를 검토한다. quiesce와 flush 조건, stale completion 처리 및 state invalidation을 정의한다.
- end-to-end data integrity를 위해 sequence number, payload length, address/offset 및 pattern을 함께 matching하는 것이 도움이 된다.

## 3. 세 가지 이해 사례

1. 가상 ID=7의 요청이 timeout된 뒤 ID=7을 새 요청에 사용하면 old completion을 새 요청으로 오인할 수 있다. 이전 요청 정리 또는 epoch 구분이 필요하다.
2. DMA ring wrap에서 index가 같아도 generation/phase가 다를 수 있다.
3. reset 전후의 raw log에서 같은 ID가 반복된다면 동일 transaction이라고 단정하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

ID allocation/reclaim, max outstanding, timeout/cancel, reset scope, epoch, completion identity/length 및 old/new buffer lifetime을 확인한다.

## 5. 면접에서 설명하기

**질문:** Tag 값이 같으면 반드시 같은 요청인가?

**답:** 아니다. tag의 재사용 시점과 context/epoch, requester identity를 함께 고려해야 한다.

## 6. 관련 개념과 참고 자료

[48-error-recovery](48-error-recovery.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md) · [122-axi-ordering](122-axi-ordering.md) · [133-pcie-completions](133-pcie-completions.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/driver-api/dmaengine/index.html>

[전체 개념 목차](README.md)
