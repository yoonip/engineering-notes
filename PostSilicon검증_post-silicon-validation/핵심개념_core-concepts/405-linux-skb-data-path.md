# 405. Linux sk_buff & Packet Path — 네트워크 버퍼·offload·소유권

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

struct sk_buff(SKB)는 Linux networking stack이 packet data 및 metadata를 표현하는 핵심 자료구조다. logical packet, linear/nonlinear storage, fragment 및 NIC DMA buffer의 관계를 구분해야 한다.

## 2. 내부 구조와 동작

```text
NIC RX DMA → Driver builds/attaches SKB → Network stack → Socket/application | TX SKB → DMA mapping → NIC
```

- SKB metadata와 data storage는 다르며 head/data/tail/end 등의 관계와 fragment/nonlinear data 지원을 이해한다. 모든 packet이 한 contiguous memory 영역에 있지 않을 수 있다.
- checksum offload, segmentation offload(GSO/TSO), receive aggregation(GRO) 등은 packet representation 및 counter 의미를 바꿀 수 있다.
- cloning/reference, ownership transfer, DMA mapping/unmap 및 driver queue completion이 적절히 연결되어야 한다. buffer lifetime은 stack 또는 NIC가 사용 중인지에 따라 달라진다.

## 3. 세 가지 이해 사례

1. GRO가 여러 wire packet을 하나의 큰 software packet representation으로 합치면 capture 지점별 packet count가 달라질 수 있다.
2. TX checksum field가 아직 계산되지 않은 buffer를 host capture에서 보더라도 NIC offload가 정상일 수 있다.
3. driver가 SKB를 너무 일찍 free하면 hardware completion 이전 DMA 접근이 문제가 될 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

packet capture point, SKB length/fragments, offload status, queue, DMA mappings, references, checksum/sequence 및 actual network delivery를 확인한다.

## 5. 면접에서 설명하기

**질문:** SKB 하나는 항상 실제 wire packet 하나와 1:1 대응하는가?

**답:** 아니다. segmentation/aggregation 및 fragment representation에 따라 달라질 수 있다.

## 6. 관련 개념과 참고 자료

[52-ethernet](52-ethernet.md) · [199-ethernet-dma-napi](199-ethernet-dma-napi.md) · [110-linux-dma-api](110-linux-dma-api.md) · [227-network-measurement](227-network-measurement.md)

- <https://docs.kernel.org/networking/skbuff.html>
- <https://docs.kernel.org/networking/segmentation-offloads.html>

[전체 개념 목차](README.md)
