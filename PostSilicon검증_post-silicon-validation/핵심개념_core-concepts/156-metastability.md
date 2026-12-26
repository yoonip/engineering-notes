# 156. Metastability & MTBF — 비동기 샘플링의 확률적 위험

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

flip-flop 입력이 sampling edge 근처에서 timing 조건을 위반하면 내부 상태가 즉시 안정된 0/1로 결정되지 않을 수 있다. metastability는 digital simulation의 X 표시와 동일하지 않은 물리 현상이다.

## 2. 내부 구조와 동작

```text
Asynchronous transition → Sampling FF → Possible metastable state → Resolution time → Downstream capture
```

- synchronizer는 추가 settling time을 제공해 metastability가 후속 logic에 전파될 가능성을 낮춘다. 발생 가능성을 절대 0으로 만들지는 않는다.
- MTBF의 단순 모델은 exp(Tresolve/τ)/(C·fclk·fdata) 형태로 설명될 수 있다. τ와 C는 cell/process 및 model에 의존하므로 임의 수치를 실제 장치에 적용하지 않는다.
- 단일 bit level, pulse, multi-bit bus 및 protocol control은 각기 다른 crossing 구조가 필요하다. timing constraint와 physical placement도 settling time에 영향을 준다.

## 3. 세 가지 이해 사례

1. synchronizer stage 사이 경로 delay가 증가하면 확보된 resolution time이 줄어들 수 있다.
2. source transition rate나 destination clock이 증가하면 일반적인 모델에서 위험 노출 빈도가 늘 수 있다.
3. 멀티비트 data를 각 bit마다 2-flop 동기화하면 metastability 확률이 낮아져도 여러 bit의 coherent sampling 문제는 남는다.

## 4. 실무에서 보는 증거와 오류 판단

clock frequencies, asynchronous event rate, synchronizer structure, placement/timing, reset 조건 및 사용한 MTBF model의 가정을 명시한다.

## 5. 면접에서 설명하기

**질문:** 2-flop synchronizer로 metastability를 완전히 제거할 수 있는가?

**답:** 아니다. 후속 회로에 전파될 확률을 낮추지만 유한한 settling time에서 위험이 완전히 사라지지는 않는다.

## 6. 관련 개념과 참고 자료

[19-cdc-rdc](19-cdc-rdc.md) · [35-static-timing](35-static-timing.md) · [155-reset-synchronization](155-reset-synchronization.md) · [182-cdc-verification](182-cdc-verification.md)

- <https://docs.amd.com/r/en-US/ug906-vivado-design-analysis>
- <https://docs.amd.com/r/en-US/ug903-vivado-using-constraints>

[전체 개념 목차](README.md)
