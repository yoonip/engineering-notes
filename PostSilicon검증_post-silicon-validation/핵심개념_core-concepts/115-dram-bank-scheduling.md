# 115. DRAM Bank Scheduling — row hit·row miss·refresh

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DRAM controller는 CPU/DMA의 logical memory request를 channel, rank, bank, row, column 등의 command sequence로 변환하고 timing 제약 아래 scheduling한다. 동일한 물리 메모리라도 access pattern에 따라 성능이 달라진다.

## 2. 내부 구조와 동작

```text
Read/write queue → Address mapping → Bank/row state → ACT/RD/WR/PRE/REF → Data bus
```

- row-buffer hit는 열린 row에 접근하는 경우이고 다른 row가 필요한 경우 precharge/activate 등의 추가 절차가 필요할 수 있다. open/closed-page policy는 구현에 따라 다르다.
- bank-level parallelism은 다른 bank의 작업을 중첩하는 데 유리할 수 있지만 공유 data bus, rank 전환 및 timing constraint에 의해 제한된다.
- refresh는 데이터 유지에 필요하며 refresh policy와 온도 조건에 따라 접근 지연·가용 대역폭에 영향을 줄 수 있다.

## 3. 세 가지 이해 사례

1. 연속 64-byte access가 같은 row에 집중되면 row hit가 늘 수 있으나 address interleave에 따라 결과는 달라진다.
2. 특정 stride가 같은 bank의 서로 다른 row를 번갈아 접근하면 conflict가 증가할 수 있다.
3. 평균 bandwidth가 높아도 refresh 시점 또는 queue contention으로 tail latency가 커질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

request size/stride, read/write ratio, channel mapping, controller counter, refresh 설정 및 latency distribution을 연결한다.

## 5. 면접에서 설명하기

**질문:** DRAM 대역폭은 CPU clock만 알면 계산되는가?

**답:** 아니다. DDR data rate, bus width/channel, controller scheduling 및 workload 특성이 함께 필요하다.

## 6. 관련 개념과 참고 자료

[15-ddr](15-ddr.md) · [81-cache-mapping](81-cache-mapping.md) · [63-performance-profiling](63-performance-profiling.md) · [117-lpddr-hbm](117-lpddr-hbm.md)

- <https://www.jedec.org/standards-documents>
- <https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM>

[전체 개념 목차](README.md)
