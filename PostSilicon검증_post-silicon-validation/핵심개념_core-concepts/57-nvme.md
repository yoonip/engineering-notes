# 57. NVMe — 고성능 저장장치 명령·queue

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

NVMe는 비휘발성 메모리 저장장치의 command와 controller interface를 규정하는 규격 계열이다. PCIe 기반 NVMe는 submission/completion queue와 doorbell, DMA 및 interrupt를 이용해 병렬 I/O를 처리한다.

## 2. 구조와 흐름

```text
Host SQ → Doorbell → NVMe controller fetch → Data DMA / command execution → CQ → Interrupt or polling
```

- host는 submission queue에 command를 배치하고 controller에 새 command를 알린다. controller는 command 실행 결과를 completion queue에 기록한다. queue memory의 순서와 ownership이 중요하다.
- namespace는 host에 제공하는 logical block address space다. controller와 namespace는 동일 객체가 아니며 LBA format 및 capability를 확인한다.
- PRP(Physical Region Page) 또는 지원되는 SGL로 data buffer 위치를 표현할 수 있다. queue depth, I/O size, access pattern 및 outstanding request가 throughput·latency에 영향을 준다.

## 3. 이해를 돕는 사례

1. 4 KiB I/O에서 100000 IOPS라면 단순 payload rate는 409.6 MB/s다. host/device overhead와 queue latency는 별도다.
2. queue depth를 높이면 처리량이 증가할 수 있지만 대기 시간과 tail latency가 악화될 수도 있다.
3. completion status가 성공해도 해당 LBA·length·data pattern의 readback이 예상과 다르면 별도의 데이터 무결성 실패다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- controller/namespace 정보, SQ/CQ ID, command ID, opcode, LBA, status, latency, reset 및 data integrity를 연결한다.
- 실제 저장장치에 destructive command를 발행하지 않으며 이 문서는 개념 학습용이다.

## 5. 스스로 설명하기

**질문:** NVMe와 PCIe는 같은 프로토콜인가?

**답:** 아니다. PCIe는 연결·전송 계층이고 NVMe는 저장장치 command와 controller interface 규격이다. NVMe는 fabrics 기반 transport도 지원한다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [13-pcie](13-pcie.md) · [46-silent-data-corruption](46-silent-data-corruption.md) · [63-performance-profiling](63-performance-profiling.md)

- [NVM Express specifications](https://nvmexpress.org/specifications/)
- [Linux NVMe documentation](https://docs.kernel.org/nvme/index.html)

[전체 개념 목차](README.md)
