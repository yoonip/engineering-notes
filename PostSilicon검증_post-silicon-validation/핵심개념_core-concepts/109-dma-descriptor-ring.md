# 109. DMA Descriptor Ring — 디스크립터·소유권·큐

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

descriptor는 DMA 엔진이 처리할 주소, 길이, 제어 및 완료 정보를 담는 자료구조다. ring은 descriptor를 순환 배열로 관리하여 여러 전송을 연속 제출한다. descriptor format과 소유권 계약은 IP마다 다르다.

## 2. 내부 구조와 동작

```text
CPU fill descriptor → Publish ownership/head → Doorbell → DMA fetch/execute → Write status → Reclaim
```

- producer와 consumer의 index 또는 ownership bit는 빈 slot과 가득 찬 slot을 구별한다. wrap 및 phase bit의 의미를 정확히 정의해야 한다.
- descriptor의 주소·길이를 모두 기록한 뒤 필요한 ordering과 cache sync를 거쳐 valid/ownership을 공개한다. completion 확인 전 재사용은 금지될 수 있다.
- descriptor memory와 payload memory의 mapping, alignment, coherency 및 DMA 방향이 서로 다를 수 있다. reset 뒤 in-flight descriptor를 어떻게 회수할지 설계한다.

## 3. 세 가지 이해 사례

1. 8개 slot 중 1개를 full/empty 구별용으로 비우는 방식이라면 유효 용량은 7개다. 다른 설계는 phase를 이용해 8개를 쓸 수도 있다.
2. descriptor의 length가 4096인데 completion bytes가 4092면 완료 표시 외에도 length 검증이 필요하다.
3. ring wrap 이후에만 오류가 생기면 head/tail modulo, phase, reclaim 및 stale completion을 의심한다.

## 4. 실무에서 보는 증거와 오류 판단

ring dump, HW/SW index, sequence ID, address, length, ownership, doorbell, completion 및 timeout 당시 in-flight 상태를 연결한다.

## 5. 면접에서 설명하기

**질문:** descriptor와 실제 DMA payload는 같은 메모리인가?

**답:** 아니다. descriptor는 전송 지시와 상태이고 payload는 전송 대상 데이터다. 각각의 mapping과 동기화 규칙을 확인한다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [28-ipc-shared-memory](28-ipc-shared-memory.md) · [110-linux-dma-api](110-linux-dma-api.md) · [113-scatter-gather](113-scatter-gather.md)

- <https://docs.kernel.org/core-api/dma-api-howto.html>
- <https://docs.kernel.org/driver-api/dmaengine/index.html>

[전체 개념 목차](README.md)
