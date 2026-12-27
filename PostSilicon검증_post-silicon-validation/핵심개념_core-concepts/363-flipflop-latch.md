# 363. Latch & Flip-Flop — 레벨과 에지 기반 상태 저장

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

latch와 flip-flop은 digital state를 저장하는 순차 논리 구조다. latch는 지정된 level 동안 입력을 반영할 수 있고 일반적인 edge-triggered flip-flop은 지정 edge에서 입력을 sample한다.

## 2. 내부 구조와 동작

```text
D input → Level-sensitive latch or edge-triggered FF → Q state → Next logic
```

- transparent latch는 enable이 활성화된 동안 input 변화가 output에 전달될 수 있다. flip-flop의 동작과 timing 제약은 library 및 architecture에 따른다.
- setup/hold, clock-to-Q, recovery/removal 등의 timing 요구는 순차 요소와 asynchronous control에 관련된다.
- RTL의 불완전한 combinational assignment는 unintended latch inference의 원인이 될 수 있다. synthesis report와 design intent를 비교한다.

## 3. 세 가지 이해 사례

1. if 조건이 false일 때 combinational output에 값을 배정하지 않으면 이전 값을 유지하는 구조가 추론될 수 있다.
2. flip-flop 두 개로 pipeline을 만들면 데이터가 각 sampling edge에서 stage를 이동한다.
3. latch 기반 time borrowing은 일반적인 FF pipeline의 timing 모델과 다를 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

clock/enable, input/output waveform, reset behavior, synthesized cell type 및 timing constraints를 확인한다.

## 5. 면접에서 설명하기

**질문:** Latch는 언제나 잘못된 설계인가?

**답:** 아니다. 의도된 구조일 수 있지만 unintended latch와 timing 요구를 구분해야 한다.

## 6. 관련 개념과 참고 자료

[34-rtl](34-rtl.md) · [35-static-timing](35-static-timing.md) · [156-metastability](156-metastability.md) · [303-logic-synthesis-lec](303-logic-synthesis-lec.md)

- <https://docs.amd.com/r/en-US/ug901-vivado-synthesis>

[전체 개념 목차](README.md)
