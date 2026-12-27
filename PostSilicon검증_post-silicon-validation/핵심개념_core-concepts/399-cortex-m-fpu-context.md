# 399. Cortex-M FPU & Lazy Stacking — 부동소수점 문맥 저장

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

FPU를 지원하는 Cortex-M은 floating-point register와 관련 상태를 사용한다. exception 또는 RTOS context switch 시 FPU context를 보존하는 방식은 실행 상태, privilege, lazy stacking 설정 및 software policy에 따라 달라진다.

## 2. 내부 구조와 동작

```text
FP execution → Exception/task switch → Save basic or extended context → Handler/task execution → Restore FP state
```

- FPU support와 enable state, floating-point ABI는 구분한다. soft/softfp/hard-float 등 compiler ABI 설정은 function interface에 영향을 줄 수 있다.
- lazy stacking은 지원 조건에서 FP register context의 저장을 필요한 시점까지 지연시킬 수 있다. exception frame 크기 및 stack usage의 실제 동작을 architecture에서 확인한다.
- RTOS는 task가 FPU를 사용할 때 context save/restore와 stack allocation의 요구를 만족해야 한다. ISR 안의 FP 사용도 latency 및 stack demand에 영향을 줄 수 있다.

## 3. 세 가지 이해 사례

1. FPU가 있는 core에서 FP instruction이 trap되면 feature enable과 execution permission을 확인한다.
2. FP를 사용하는 ISR이 처음 실행될 때 추가 context save가 발생하여 latency가 달라질 수 있다.
3. 두 task의 FP result가 서로 섞이는 증상은 arithmetic 자체 외에 context switch의 저장 범위도 조사해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

core FPU feature, compiler ABI, FP control/context state, exception frame type, stack high-water mark, RTOS policy 및 latency를 비교한다.

## 5. 면접에서 설명하기

**질문:** FPU를 지원하는 CPU이면 모든 floating-point context가 OS에서 자동 보존되는가?

**답:** 아니다. architecture 및 RTOS/kernel의 context management 계약이 필요하다.

## 6. 관련 개념과 참고 자료

[74-abi-stack](74-abi-stack.md) · [192-floating-point](192-floating-point.md) · [391-cortex-m-exception-return](391-cortex-m-exception-return.md) · [26-rtos](26-rtos.md)

- <https://developer.arm.com/documentation>
- <https://github.com/ARM-software/abi-aa>

[전체 개념 목차](README.md)
