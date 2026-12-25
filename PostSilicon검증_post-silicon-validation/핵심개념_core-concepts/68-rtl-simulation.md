# 68. RTL Simulation — 테스트벤치·파형·검증 모델

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

RTL simulation은 HDL 모델을 주어진 입력과 시간·event scheduling 규칙에 따라 실행하여 logical behavior를 관찰하는 방법이다. 실제 합성된 FPGA 또는 ASIC의 신호를 sampling하는 ILA와 다르다.

## 2. 구조와 흐름

```text
Testbench stimulus → RTL design under test → Simulator event scheduling → Monitor/scoreboard/assertions → Waveform/result
```

- testbench는 clock/reset, stimulus, monitor 및 expected-output comparison을 구성한다. self-checking testbench는 사람이 파형을 눈으로 확인하는 것 외에 자동 판정 기준을 제공한다.
- directed test는 지정된 시나리오에 초점을 두며 constrained-random test는 정의된 제약 아래 입력 조합을 확장한다. seed와 coverage를 기록한다.
- assertion은 cycle·event 간 property를 검사하고 scoreboard는 관측 transaction과 expected transaction을 비교한다. zero-delay RTL, timing-annotated simulation, emulation 및 실측의 차이를 유지한다.

## 3. 이해를 돕는 사례

1. AXI VALID가 올라오고 READY가 3 cycle 뒤에 올라오는 scenario에서 stall 중 payload 유지와 정확히 1회 handshake 여부를 확인할 수 있다.
2. FIFO wrap-around test에서는 write/read 순서를 reference queue와 비교하고 full/empty 경계를 각각 평가한다.
3. simulation에 race 또는 uninitialized state가 있으면 X가 나타날 수 있다. simulator의 X semantics와 실제 silicon의 전기적 metastability를 동일시하지 않는다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- DUT revision, simulator/version, testbench, clock/reset, seed, simulation duration, assertion, scoreboard 및 waveform을 연결한다.
- simulation PASS는 실행한 입력·model의 범위에 한정되며 physical timing, SI/PI, PVT 및 analog 현상 검증 결과를 대신하지 않는다.

## 5. 스스로 설명하기

**질문:** VCS와 ILA의 차이는?

**답:** VCS는 HDL 등을 실행하는 simulation 도구이고 ILA는 구현된 FPGA에서 실제 내부 신호를 capture하는 도구다. 두 파형의 근거와 시간 모델이 다르다.

## 6. 관련 개념과 참고 자료

[14-axi-amba](14-axi-amba.md) · [19-cdc-rdc](19-cdc-rdc.md) · [34-rtl](34-rtl.md) · [36-formal-verification](36-formal-verification.md) · [43-debug-jtag](43-debug-jtag.md)

- [Verilator documentation](https://verilator.org/guide/latest/)
- [cocotb documentation](https://docs.cocotb.org/)
- [AMD Vivado Programming and Debugging](https://docs.amd.com/r/en-US/ug908-vivado-programming-debugging)

[전체 개념 목차](README.md)
