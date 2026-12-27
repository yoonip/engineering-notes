# 366. Asynchronous FIFO — Gray pointer와 서로 다른 clock

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

async FIFO는 independent write/read clock 사이에서 순서가 유지된 data transfer를 지원하는 queue 구조다. storage, local pointer 및 synchronized remote pointer를 이용하여 full/empty를 판단할 수 있다.

## 2. 내부 구조와 동작

```text
Write clock domain → Dual-port storage → Read clock domain | Gray pointers cross through synchronizers
```

- binary pointer는 increment와 address 계산에 사용될 수 있고 Gray representation은 인접 count 간 한 bit 변화의 특성을 이용한다. multi-bit crossing의 physical skew 조건도 중요하다.
- full/empty 판정은 pointer의 wrap/phase 및 synchronized remote value를 기반으로 한다. remote pointer의 observation delay 때문에 flag가 보수적으로 유지될 수 있다.
- 한쪽 reset, independent clock stop, write/read rate mismatch 및 overflow/underflow 정책은 명시된 interface contract에 따라 처리한다.

## 3. 세 가지 이해 사례

1. 3-bit binary 3→4는 011→100으로 여러 bit가 바뀌지만 Gray code는 일반 reflected Gray에서 010→110으로 한 bit가 바뀐다.
2. reader가 멈춘 동안 writer가 계속 진행하면 유한 FIFO는 결국 full이 된다.
3. reset 이후 양쪽 epoch가 다르면 같은 pointer 값의 의미가 달라질 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

clock ratios/phase, pointer width/encoding, synchronized pointers, occupancy/flags, accepted write/read sequence, reset alignment 및 crossing timing을 검토한다.

## 5. 면접에서 설명하기

**질문:** Gray encoding만 추가하면 어떤 multi-bit CDC도 안전해지는가?

**답:** 아니다. 적용 가능한 sequence, synchronizer, skew constraints 및 protocol이 함께 필요하다.

## 6. 관련 개념과 참고 자료

[19-cdc-rdc](19-cdc-rdc.md) · [128-fifo-flow-control](128-fifo-flow-control.md) · [182-cdc-verification](182-cdc-verification.md) · [294-transaction-identity-epoch](294-transaction-identity-epoch.md)

- <https://docs.amd.com/r/en-US/ug906-vivado-design-analysis>
- <https://docs.amd.com/r/en-US/ug903-vivado-using-constraints>

[전체 개념 목차](README.md)
