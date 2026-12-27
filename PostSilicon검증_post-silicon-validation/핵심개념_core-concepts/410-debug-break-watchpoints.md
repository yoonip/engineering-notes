# 410. Breakpoint & Watchpoint — 실행 정지와 데이터 접근 관측

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

breakpoint는 특정 instruction 실행 위치 등의 조건에서 debugger가 실행을 멈추도록 하는 기능이고 watchpoint는 지원되는 data access 조건을 관측하는 debug resource다. hardware 및 software 방식의 차이와 관측 영향을 이해해야 한다.

## 2. 내부 구조와 동작

```text
Debugger sets supported condition → CPU/debug monitor observes match → Stop/exception/trace → Inspect state
```

- hardware breakpoint는 제한된 comparator/resource를 사용하고 software breakpoint는 code instruction을 교체하는 등 target별 방식으로 구현될 수 있다. read-only code 및 instruction cache 조건이 관련된다.
- watchpoint의 address/size/access type 및 alignment 지원 범위는 core architecture에 따라 다르다. CPU access 관측이 외부 DMA master의 모든 memory write를 포함한다고 가정하지 않는다.
- halt는 다른 core, timer, DMA, watchdog 및 peripheral에 영향을 줄 수 있다. stopping과 non-halting trace의 evidence를 구분한다.

## 3. 세 가지 이해 사례

1. buffer가 바뀌었지만 CPU watchpoint가 발생하지 않으면 외부 DMA, 다른 core, watchpoint 설정 범위 등의 가능성을 확인한다.
2. software breakpoint에서 실행 code를 변경한 경우 debugger의 복원 및 instruction-cache synchronization 규칙이 중요하다.
3. 정지 상태에서는 실패가 재현되지 않는다면 timing-sensitive bug를 의심하고 trace/first-failure capture를 고려한다.

## 4. 실무에서 보는 증거와 오류 판단

target core/debug support, breakpoint type, watch address/range, access class, PC/context, artifact symbols, halt scope 및 timing perturbation을 기록한다.

## 5. 면접에서 설명하기

**질문:** watchpoint가 발생하지 않으면 해당 memory는 전혀 변경되지 않은 것인가?

**답:** 아니다. 관측 대상 master, 범위, 구현 및 debug 상태의 한계가 있다.

## 6. 관련 개념과 참고 자료

[43-debug-jtag](43-debug-jtag.md) · [75-exception-syndrome](75-exception-syndrome.md) · [88-coresight-trace](88-coresight-trace.md) · [174-first-failure](174-first-failure.md)

- <https://sourceware.org/gdb/current/onlinedocs/gdb.html>
- <https://developer.arm.com/documentation>

[전체 개념 목차](README.md)
