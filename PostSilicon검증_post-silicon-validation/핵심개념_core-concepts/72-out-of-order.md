# 72. Superscalar·Out-of-Order — 다중 발행과 비순차 실행

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

superscalar core는 한 cycle에 여러 명령을 발행할 수 있고 out-of-order core는 의존성과 자원이 허용하는 범위에서 실행 순서를 재배치해 유휴 시간을 줄인다. architectural state와 내부 실행 순서는 구별한다.

## 2. 내부 구조와 동작

```text
Decode → Rename → Issue queue → Execution units → Reorder buffer / retire
```

- register renaming은 동일 architectural register 이름으로 인한 일부 false dependency(WAR/WAW)를 제거한다. 실제 데이터 의존성 RAW는 남는다.
- ROB 또는 유사 구조는 명령 완료 상태를 추적하고 precise exception과 architectural retirement를 지원한다. store buffer 및 load queue가 메모리 실행을 관리할 수 있다.
- 메모리 모델은 다른 관측자에게 보이는 순서를 규정한다. CPU의 비순차 실행 자체와 프로그래밍 언어의 data race는 동일 개념이 아니다.

## 3. 세 가지 이해 사례

1. 독립적인 add와 multiply는 서로 다른 실행 unit이 있으면 병렬 처리될 수 있다.
2. 앞선 load가 cache miss여도 독립 명령은 진행할 수 있으나 dependent 명령은 기다린다.
3. issue width 4는 항상 IPC=4라는 뜻이 아니다. dependency·cache·branch·retirement 제한이 생긴다.

## 4. 실무에서 보는 증거와 오류 판단

instruction mix, dependency chain, frontend/backend stall 및 memory latency를 분리해 성능을 해석한다.

## 5. 면접에서 설명하기

**질문:** Out-of-order CPU는 C 소스 순서대로 결과를 내지 않아도 되는가?

**답:** ISA 및 언어의 관측 가능한 동작과 ordering 계약을 만족해야 한다. 내부 실행 순서의 자유는 결과 임의 변경을 허용하지 않는다.

## 6. 관련 개념과 참고 자료

[70-cpu-pipeline](70-cpu-pipeline.md) · [71-branch-prediction](71-branch-prediction.md) · [12-memory-ordering](12-memory-ordering.md) · [87-pmu](87-pmu.md)

- <https://developer.arm.com/documentation>
- <https://docs.kernel.org/core-api/wrappers/memory-barriers.html>

[전체 개념 목차](README.md)
