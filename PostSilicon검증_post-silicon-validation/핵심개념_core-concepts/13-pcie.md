# 13. PCI Express — PCIe 링크와 트랜잭션

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

PCIe는 point-to-point 고속 직렬 링크로 Root Complex, switch, endpoint를 연결하는 패킷 기반 인터페이스다. 링크가 형성된 뒤 장치를 열거하고 configuration space와 BAR를 통해 자원을 설정한다.

## 2. 구조와 흐름

```text
CPU/Root Complex → PCIe fabric → Endpoint | LTSSM → Enumeration → BAR/MSI → I/O
```

- Transaction Layer는 Memory/Configuration Request와 Completion 등의 TLP를 다룬다. Data Link Layer는 링크 수준의 신뢰성을 제공하고 Physical Layer는 전기적 전달·training을 담당한다.
- LTSSM은 Detect, Polling, Configuration, L0 등 링크 상태를 관리한다. 링크 속도와 폭은 협상 결과이며 endpoint가 지원한다고 반드시 최대 값으로 동작하는 것은 아니다.
- BAR는 endpoint 자원의 주소 공간 요구를 표현한다. OS가 배정한 MMIO 영역과 장치 내부 register offset을 구분한다. AER는 PCIe 오류 보고 메커니즘이며 모든 실패가 AER로 드러나는 것은 아니다.

## 3. 이해를 돕는 사례

1. Gen2 x2는 5 GT/s × 2 lane × 8/10 = 8 Gbit/s, 즉 단방향 약 1 GB/s의 부호화 이후 이론 상한이다. TLP overhead와 구현 때문에 실제 payload throughput은 더 작다.
2. lspci에는 endpoint가 보이지만 BAR read가 실패한다면 enumeration 성공과 MMIO 정상 동작을 분리한다.
3. C2H 전송에서 CRC mismatch가 발생해도 링크가 L0이고 AER가 없다면 descriptor·주소·cache·RTL 데이터 경로 등의 가설을 유지한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- link width/speed, LTSSM, configuration space, BAR range, DMA 방향, MSI 및 AER 기록을 계층별로 본다.
- reset/retrain 뒤 endpoint 상태와 outstanding transaction 처리, OS의 재열거 여부를 따로 확인한다.

## 5. 스스로 설명하기

**질문:** PCIe link up이면 validation이 끝난 것인가?

**답:** 아니다. Link training 이후 configuration, MMIO, interrupt, DMA, 데이터 무결성, 성능, reset recovery를 별도로 검증한다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [14-axi-amba](14-axi-amba.md) · [16-serdes](16-serdes.md) · [48-error-recovery](48-error-recovery.md)

- [Linux PCI documentation](https://docs.kernel.org/PCI/index.html)
- [PCI-SIG specifications](https://pcisig.com/specifications)

[전체 개념 목차](README.md)
