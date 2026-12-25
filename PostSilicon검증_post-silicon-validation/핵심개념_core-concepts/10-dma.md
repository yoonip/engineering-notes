# 10. DMA — 직접 메모리 접근과 descriptor

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

DMA는 CPU가 모든 byte를 복사하지 않아도 장치 또는 DMA engine이 메모리와 데이터를 전송하도록 하는 방식이다. CPU는 설정·ownership·completion·오류 처리에 참여한다.

## 2. 구조와 흐름

```text
CPU prepares buffer/descriptor → Doorbell → DMA engine transfers → Completion/IRQ → CPU consumes
```

- simple DMA는 주소·길이 등으로 단일 전송을 설정하는 경우가 많고, scatter-gather는 여러 descriptor로 분산된 buffer를 표현한다. ring의 head/tail 및 ownership 의미는 장치마다 다르다.
- streaming DMA mapping은 방향과 수명을 명시하고 CPU/device 접근 전환 시 규칙을 지킨다. coherent allocation은 descriptor 공유에 유용하지만 publication ordering이 여전히 필요하다.
- completion은 데이터가 예상 범위·길이·순서로 도착했다는 독립 검증을 대신하지 않는다. timeout, partial completion, stale descriptor, reset 후 잔여 요청을 고려한다.

## 3. 이해를 돕는 사례

1. CPU가 descriptor의 valid bit를 주소/길이보다 먼저 장치에 공개하면 device가 초기화되지 않은 값을 읽을 수 있다. 올바른 barrier 및 doorbell 순서를 사용한다.
2. 길이 4096을 요청했는데 4092 byte만 바뀌면 완료 인터럽트가 발생해도 전송 계약 위반일 수 있다.
3. 4 GiB 이상 DMA 주소를 32-bit descriptor에 잘못 잘라 넣으면 의도하지 않은 낮은 주소에 접근할 수 있다. DMA mask와 hardware address width를 확인한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 주소·길이·DMA 방향·정렬·descriptor dump·completion count·CRC와 최초 mismatch offset을 연결한다.
- DMA timeout 후 buffer를 즉시 재사용하지 말고 엔진이 정지되거나 소유권이 반환된 근거를 확보한다.

## 5. 스스로 설명하기

**질문:** DMA를 사용하면 CPU는 아무 일도 하지 않는가?

**답:** 아니다. 전송 준비와 mapping, doorbell, completion 처리, 동기화, 오류 복구가 CPU·드라이버의 역할이다.

## 6. 관련 개념과 참고 자료

[06-linux-device-driver](06-linux-device-driver.md) · [08-cache-coherency](08-cache-coherency.md) · [09-mmu-iommu](09-mmu-iommu.md) · [12-memory-ordering](12-memory-ordering.md)

- [Linux DMA API HOWTO](https://docs.kernel.org/core-api/dma-api-howto.html)
- [Linux DMA engine API](https://docs.kernel.org/driver-api/dmaengine/index.html)

[전체 개념 목차](README.md)
