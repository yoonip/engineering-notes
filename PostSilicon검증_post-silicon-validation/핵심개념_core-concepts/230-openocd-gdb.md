# 230. OpenOCD & GDB — 디버그 서버와 디버거 계층

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

OpenOCD는 지원되는 probe와 target debug architecture 사이에서 접근을 제공하는 debug server이고 GDB는 source/instruction/register/stack 등을 분석하는 debugger다. debug transport, server, symbol file 및 target runtime은 각각 역할이 다르다.

## 2. 내부 구조와 동작

```text
GDB / debugger frontend → Remote protocol → OpenOCD → JTAG/SWD probe → Target debug logic
```

- GDB는 target과 통신하며 breakpoint, register/memory 관측 및 실행 제어 등을 제공할 수 있다. OpenOCD는 target configuration, transport 및 debug adapter 관련 기능을 제공한다.
- hardware breakpoint와 software breakpoint는 지원 수, code memory 접근 가능성 및 execution effect가 다르다. watchpoint 역시 target debug resource에 의해 제한된다.
- halt/resume는 watchdog, timer, DMA 또는 다른 core의 실행에 영향을 줄 수 있다. executable/debug symbol, target load address 및 running artifact revision을 일치시킨다.

## 3. 세 가지 이해 사례

1. GDB가 함수 이름을 보여주지만 잘못된 ELF를 사용하면 실제 PC의 의미가 틀릴 수 있다.
2. OpenOCD의 adapter 연결은 정상인데 target examination이 실패하면 transport, chain, reset/power 및 target configuration을 구분한다.
3. breakpoint를 걸었을 때만 오류가 재현되지 않으면 관측의 timing perturbation을 고려한다.

## 4. 실무에서 보는 증거와 오류 판단

probe/transport, target config, server/debugger version, target state, PC/register, ELF hash, breakpoint type 및 halt의 영향 범위를 기록한다.

## 5. 면접에서 설명하기

**질문:** OpenOCD와 GDB는 동일한 프로그램인가?

**답:** 아니다. OpenOCD는 주로 target 접근 서버이며 GDB는 debugger 역할을 한다. 함께 연결해 사용할 수 있다.

## 6. 관련 개념과 참고 자료

[43-debug-jtag](43-debug-jtag.md) · [88-coresight-trace](88-coresight-trace.md) · [104-kernel-crash-logs](104-kernel-crash-logs.md) · [229-jtag-tap](229-jtag-tap.md)

- <https://openocd.org/doc/html/index.html>
- <https://sourceware.org/gdb/current/onlinedocs/gdb.html>

[전체 개념 목차](README.md)
