# 357. SATA & AHCI — 저장장치 연결과 호스트 제어

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SATA는 storage device와 host 사이의 serial interface/protocol 계열이고 AHCI는 SATA host controller를 software가 제어하기 위한 interface 규격이다. storage command set, transport 및 controller programming model을 구분한다.

## 2. 내부 구조와 동작

```text
Block layer → AHCI command list/table → SATA link → Drive command processing → DMA/status/interrupt
```

- AHCI의 command list, command table, data descriptor 및 port state는 controller의 programming model에 관련된다. 실제 register/descriptor format을 AHCI 사양에서 확인한다.
- SATA link의 physical rate와 coding 이후 theoretical capacity, storage media sustained throughput은 서로 다른 지표다.
- NCQ(Native Command Queuing)는 지원 drive와 host가 여러 명령을 관리할 수 있도록 한다. ordering, completion, flush 및 reset recovery 요구를 확인한다.

## 3. 세 가지 이해 사례

1. 가상 storage device가 SATA 6 Gbit/s link를 협상해도 실제 read throughput은 media/controller 및 protocol overhead에 의해 낮을 수 있다.
2. port link는 up이지만 drive command가 timeout되면 physical link와 command/DMA/error status를 분리한다.
3. NCQ를 사용하는 경우 completion order와 request identity를 올바르게 matching해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

negotiated link speed, controller/port state, command opcode/tag, descriptors, DMA bytes, completion/error status, storage persistence 및 reset history를 기록한다.

## 5. 면접에서 설명하기

**질문:** AHCI와 NVMe는 같은 queue interface인가?

**답:** 아니다. AHCI는 주로 SATA host controller interface이고 NVMe는 다른 storage command/controller interface 규격이다.

## 6. 관련 개념과 참고 자료

[57-nvme](57-nvme.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md) · [200-storage-persistence](200-storage-persistence.md) · [251-block-mq](251-block-mq.md)

- <https://sata-io.org/>
- <https://www.intel.com/content/www/us/en/io/serial-ata/serial-ata-ahci-spec-rev1-3-1.html>

[전체 개념 목차](README.md)
