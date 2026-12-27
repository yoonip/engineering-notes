# 359. Accelerator Double Buffering — DMA와 계산의 중첩

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

double buffering/ping-pong buffering은 두 buffer를 번갈아 사용하여 한 buffer에서 계산하거나 소비하는 동안 다른 buffer를 다음 data로 채우는 방식이다. DMA와 compute의 overlap으로 pipeline throughput을 개선할 수 있지만 ownership 및 dependency가 중요하다.

## 2. 내부 구조와 동작

```text
DMA fills buffer A → Compute consumes A while DMA fills B → Completion/fence → Swap roles → Repeat
```

- buffer별 state(empty/filling/ready/in-use 등)와 producer/consumer ownership transition을 정의한다. DMA completion과 compute consumption 완료의 fence가 다를 수 있다.
- ideal overlap에서 iteration의 지속 시간은 transfer와 compute time의 합이 아니라 느린 stage에 가까워질 수 있다. startup/drain, shared memory bandwidth 및 scheduling overhead가 추가된다.
- tile shape, partial tile, alignment, buffer capacity 및 cache synchronization 조건을 확인한다. buffer overwrite와 stale data를 방지한다.

## 3. 세 가지 이해 사례

1. 가상 transfer 4 ms, compute 6 ms인 독립 stage는 serial 10 ms 대비 ideal steady-state 약 6 ms/iteration에 가까워질 수 있다. 실제 자원 경쟁은 제외한다.
2. DMA가 buffer A를 다시 채우기 전에 compute가 A를 완전히 소비했는지 확인해야 한다.
3. 마지막 partial tile에서 남은 element가 buffer의 이전 iteration data와 섞이지 않도록 유효 범위 및 padding을 처리한다.

## 4. 실무에서 보는 증거와 오류 판단

buffer identities/addresses, tile sequence, DMA and compute start/end, ownership/fence, overlap timing, memory traffic, final numerical oracle를 기록한다.

## 5. 면접에서 설명하기

**질문:** double buffering을 쓰면 성능이 항상 두 배가 되는가?

**답:** 아니다. stage balance, memory bandwidth, overhead 및 available local memory에 따라 달라진다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [190-npu-systolic](190-npu-systolic.md) · [193-tensor-layout](193-tensor-layout.md) · [240-accelerator-runtime-queues](240-accelerator-runtime-queues.md)

- <https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/>
- <https://docs.kernel.org/driver-api/dma-buf.html>

[전체 개념 목차](README.md)
