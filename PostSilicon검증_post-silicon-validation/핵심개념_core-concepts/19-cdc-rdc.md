# 19. CDC/RDC — 클록·리셋 도메인 교차

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

CDC(Clock Domain Crossing)는 서로 다른 clock domain 간 신호 전달, RDC(Reset Domain Crossing)는 독립적인 reset 동작에서 발생하는 신호·상태 전달 문제다. 비동기 sampling은 metastability와 데이터 불일치의 위험을 만든다.

## 2. 구조와 흐름

```text
Source domain → Synchronizer / handshake / async FIFO → Destination domain
```

- 단일 bit의 안정된 level 신호에는 목적에 맞는 다단 synchronizer를 사용할 수 있다. metastability 발생 가능성을 없애는 것이 아니라 충분한 settling 시간을 제공해 실패 확률을 낮춘다.
- 짧은 pulse는 느린 domain에서 놓칠 수 있다. toggle, pulse stretching 또는 request/acknowledge handshake 등 요구에 맞는 구조가 필요하다.
- 여러 bit를 독립적으로 동기화하면 서로 다른 cycle에 도착해 일관되지 않은 값이 될 수 있다. async FIFO는 별도 clock, pointer 및 적절한 Gray-code crossing과 timing constraint를 활용한다.

## 3. 이해를 돕는 사례

1. 100 MHz domain에서 10 ns짜리 pulse를 25 MHz domain이 반드시 포착한다는 보장은 없다.
2. binary counter가 0111→1000으로 바뀔 때 독립적인 bit crossing으로 중간 조합을 관측할 수 있다. Gray encoding은 연속 값에서 한 bit 변화라는 특성을 제공하지만 물리적 skew constraint도 중요하다.
3. 한 domain만 reset되어 FIFO pointer를 초기화하고 상대 domain은 이전 상태를 보유하면 full/empty 해석이 깨질 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- clock 관계, 신호 타입, reset 순서, crossing 구조, STA constraint, protocol progress 및 재현 조건을 확인한다.
- RTL simulation에서 X나 오류가 없다고 analog metastability가 없다고 단정하지 않는다.

## 5. 스스로 설명하기

**질문:** 모든 CDC 신호에 2-flop synchronizer를 쓰면 되는가?

**답:** 아니다. 단일 level, pulse, multi-bit bus, FIFO, handshake마다 필요한 구조와 조건이 다르다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [17-clock-reset](17-clock-reset.md) · [34-rtl](34-rtl.md) · [35-static-timing](35-static-timing.md)

- [AMD Vivado Design Analysis](https://docs.amd.com/r/en-US/ug906-vivado-design-analysis)
- [AMD Vivado Constraints](https://docs.amd.com/r/en-US/ug903-vivado-using-constraints)

[전체 개념 목차](README.md)
