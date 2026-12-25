# 36. Formal Verification — 속성 기반 형식 검증

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

명시한 모델과 가정 아래 모든 허용 상태·입력에 대해 property가 성립하는지 수학적 방법으로 분석한다. simulation의 선택된 입력 실행과 접근 방식이 다르며 실제 silicon의 모든 물리 현상을 증명하는 것은 아니다.

## 2. 구조와 흐름

```text
Design model + Assumptions + Property → Formal engine → Proof / Counterexample / Inconclusive
```

- safety property는 잘못된 사건이 일어나지 않는 조건이고 liveness property는 요구 사건이 언젠가 일어나는 조건이다. liveness에는 환경의 progress/fairness 가정이 필요할 수 있다.
- bounded model checking은 주어진 bound 내 counterexample을 찾는다. 그 범위에서 실패가 없다는 결과를 일반적인 무한 시간 proof와 구분한다.
- assumption은 허용 환경을 제한한다. 과도한 assumption은 실제 가능한 결함을 제외할 수 있고 unreachable condition은 vacuous proof를 만들 수 있다.

## 3. 이해를 돕는 사례

1. AXI payload stability property를 'VALID && !READY이면 다음 cycle까지 payload 유지'라는 의도로 기술할 수 있다. reset과 handshake 조건을 정확히 정의해야 한다.
2. FIFO의 overflow 방지 property가 PASS라도 read data 순서 property를 따로 정의하지 않았다면 순서 정확성은 입증되지 않았다.
3. READY가 항상 1이라고 가정하면 backpressure 구간의 bug가 proof 대상에서 제외될 수 있다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- property coverage, assumptions, reset model, proof bound, vacuity 및 counterexample을 읽는다.
- model에 없는 analog behavior와 실제 integration 조건은 별도 검증 대상이다.

## 5. 스스로 설명하기

**질문:** Formal PASS면 다른 검증이 필요 없는가?

**답:** 아니다. proof는 표현된 property와 model 및 assumptions의 범위에 한정된다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [19-cdc-rdc](19-cdc-rdc.md) · [34-rtl](34-rtl.md) · [68-rtl-simulation](68-rtl-simulation.md)

- [SymbiYosys documentation](https://symbiyosys.readthedocs.io/)
- [Yosys documentation](https://yosyshq.readthedocs.io/)

[전체 개념 목차](README.md)
