# 15. DDR/DRAM — 메모리 초기화와 접근

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

DRAM은 capacitor 기반 셀의 전하를 이용하는 휘발성 메모리이며 주기적인 refresh가 필요하다. DDR SDRAM은 clock 양쪽 edge에 데이터 전송을 활용한다. memory controller와 PHY가 CPU 요청을 DRAM 명령·전기 신호로 변환한다.

## 2. 구조와 흐름

```text
CPU/DMA → Memory controller → DDR PHY → Channel/rank/bank → Row buffer → DRAM cells
```

- ACTIVATE는 bank의 row를 열고 READ/WRITE는 column을 대상으로 한다. PRECHARGE와 REFRESH, tRCD/tRP/tRAS 등의 제약 때문에 동일 byte 수라도 접근 패턴별 지연이 다르다.
- DDR 초기화는 메모리 규격과 플랫폼에 맞는 모드 설정 및 training을 포함할 수 있다. write leveling, read gate, sampling window 등의 절차는 세대·PHY 구현에 따라 다르다.
- bandwidth는 데이터 전송률과 bus width의 곱으로 근사한다. 실제 throughput은 refresh, command overhead, bank conflict, queueing, read/write 전환 등에 영향을 받는다. ECC는 지원 범위와 오류 유형에 따라 correction/detection을 제공한다.

## 3. 이해를 돕는 사례

1. DDR 전송률 1600 MT/s, 64-bit payload bus의 이상적인 대역폭은 1600×10^6×8=12.8 GB/s다. 실측 결과를 뜻하지 않는다.
2. 연속 주소는 row locality 덕분에 유리할 수 있지만 address mapping에 따라 bank conflict가 발생할 수 있다.
3. 정상 boot 이후 특정 온도나 특정 pattern에서만 mismatch가 발생한다면 DDR timing margin뿐 아니라 전원, cache, DMA 경로, 테스트의 주소 범위를 함께 검토한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- training 결과, rank/channel, address, data pattern, read/write direction, ECC syndrome, 온도·전압 및 first failure를 기록하는 이유를 이해한다.
- 메모리 테스트가 통과해도 전체 주소·pattern·PVT·refresh corner를 모두 검증한 것은 아니다.

## 5. 스스로 설명하기

**질문:** DDR의 MT/s와 MHz는 왜 다르게 표시되는가?

**답:** DDR 데이터 전송은 clock 양쪽 edge를 활용할 수 있어 전송 횟수와 clock 주파수는 같은 물리량이 아니다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [10-dma](10-dma.md) · [18-power-thermal](18-power-thermal.md) · [39-ecc-ras](39-ecc-ras.md)

- [JEDEC standards](https://www.jedec.org/standards-documents)
- [AMD Zynq-7000 TRM](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM)

[전체 개념 목차](README.md)
