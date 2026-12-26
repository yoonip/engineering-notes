# 229. JTAG TAP & Boundary Scan — 상태 머신과 스캔 경로

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

JTAG은 IEEE 1149.1 계열 Test Access Port를 통해 instruction/data register를 선택하고 serial scan을 수행하는 표준 interface다. CPU debug와 boundary scan은 JTAG transport 위의 기능으로 구분한다.

## 2. 내부 구조와 동작

```text
TMS/TCK → TAP state machine → Select IR or DR → Shift TDI/TDO → Update/Capture
```

- TAP에는 Test-Logic-Reset, Run-Test/Idle, Select/Capture/Shift/Update IR/DR 등의 상태가 정의된다. TMS가 TCK edge에서 상태 전이를 결정한다.
- IR은 instruction 선택, DR은 해당 instruction에 연결된 data register를 의미한다. IDCODE/BYPASS 및 boundary scan 기능의 실제 지원 여부와 register 길이는 device 정보에 따른다.
- 여러 device의 scan chain에서는 chain order, IR length, reset 상태 및 TDO timing이 중요하다. JTAG 접근 성공과 CPU debug authorization은 동일하지 않다.

## 3. 세 가지 이해 사례

1. IDCODE를 정상적으로 읽을 수 있어도 CPU debug port가 reset 또는 접근 제한으로 인해 사용할 수 없을 수 있다.
2. 여러 device의 IR length를 잘못 설정하면 이후 scan data의 bit alignment가 틀어질 수 있다.
3. boundary scan은 지원되는 I/O cell의 연결/상태를 관측할 수 있지만 CPU 내부 모든 register를 자동으로 제공하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

TAP state, chain order, IDCODE, IR/DR length, TCK rate, transport/probe 설정, debug authorization 및 scan errors를 확인한다.

## 5. 면접에서 설명하기

**질문:** JTAG가 연결되면 CPU를 반드시 halt하거나 memory를 읽을 수 있는가?

**답:** 아니다. transport, debug architecture, power/reset 및 authorization 지원 조건이 모두 맞아야 한다.

## 6. 관련 개념과 참고 자료

[43-debug-jtag](43-debug-jtag.md) · [88-coresight-trace](88-coresight-trace.md) · [49-dft](49-dft.md) · [230-openocd-gdb](230-openocd-gdb.md)

- <https://standards.ieee.org/>
- <https://openocd.org/doc/html/index.html>

[전체 개념 목차](README.md)
