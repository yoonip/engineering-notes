# 43. Hardware Debug — JTAG·SWD·OpenOCD·GDB·ILA

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

실행 중 또는 정지된 시스템의 내부 상태를 관측하고 실패 원인을 좁히는 방법과 도구의 계층을 뜻한다. JTAG/SWD는 접근 transport, OpenOCD는 debug server, GDB는 debugger, ILA는 FPGA 내부 신호 capture 도구다.

## 2. 구조와 흐름

```text
Debugger → Debug server/probe → JTAG/SWD access → CPU/debug registers | ILA → sampled RTL signals
```

- JTAG TAP은 TCK/TMS/TDI/TDO 등을 이용해 scan instruction 및 data register에 접근한다. CPU debug, boundary scan 등은 목적과 지원 기능이 다르다. SWD는 Arm debug 계열에서 사용하는 별도 transport다.
- OpenOCD와 GDB는 target halt/resume, breakpoint, register 및 memory 관측 등에 협력할 수 있다. halt가 system timing·watchdog·다른 master의 동작에 영향을 줄 수 있다.
- ILA는 실제 FPGA에 구현된 probe 신호를 지정 clock으로 sampling해 trigger와 capture를 수행한다. RTL simulator waveform은 모델 실행 결과이며 ILA capture와 다르다.

## 3. 이해를 돕는 사례

1. CPU PC가 exception handler에 머물러 있다면 fault syndrome·fault address·stack frame으로 첫 예외를 좁힐 수 있다.
2. AXI VALID/READY를 ILA로 보면 실제 handshake cycle을 확인할 수 있지만 관측하지 않은 신호의 상태까지 자동으로 아는 것은 아니다.
3. breakpoint를 걸었을 때만 증상이 사라진다면 timing-sensitive race나 peripheral 진행 조건을 의심한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 대상 revision, debug access 상태, register dump, PC/SP, trigger, sample clock 및 capture depth를 함께 기록한다.
- 관측 동작이 target state를 변경할 수 있다는 점과 timeout·trace 누락을 고려한다.

## 5. 스스로 설명하기

**질문:** ILA와 JTAG는 경쟁하는 동일 도구인가?

**답:** 아니다. JTAG는 접근 경로이며 ILA는 FPGA 내부 논리 신호를 capture하는 기능이다. ILA 데이터 접근에 JTAG가 쓰일 수 있다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [17-clock-reset](17-clock-reset.md) · [34-rtl](34-rtl.md) · [68-rtl-simulation](68-rtl-simulation.md)

- [OpenOCD User's Guide](https://openocd.org/doc/html/index.html)
- [GDB documentation](https://sourceware.org/gdb/documentation/)
- [AMD Vivado Programming and Debugging](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging)

[전체 개념 목차](README.md)
