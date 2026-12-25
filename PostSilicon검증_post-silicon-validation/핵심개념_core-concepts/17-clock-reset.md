# 17. Clock & Reset — 클록과 리셋 시퀀스

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

클록은 순차 회로의 시간 기준이고 리셋은 정의된 시작 상태를 만드는 제어 신호다. SoC는 여러 clock domain, PLL, gate, divider, reset domain으로 구성되므로 초기화 순서와 domain별 상태가 중요하다.

## 2. 구조와 흐름

```text
Power stable → Reference clock → PLL/clock stable → Domain reset release → Initialization → Ready
```

- PLL은 기준 clock으로부터 목표 주파수·위상의 clock을 생성한다. lock indication이 의미하는 범위는 구현에 따라 다르고 clock gate와 reset의 조합도 확인해야 한다.
- synchronous reset은 해당 clock edge에서 반영된다. asynchronous reset은 clock과 독립적으로 assert할 수 있으나 deassert 시 recovery/removal 제약과 domain별 동기화가 중요하다.
- cold reset, warm reset, peripheral reset, watchdog reset은 초기화되는 상태 범위가 다를 수 있다. retained register, memory, in-flight transaction이 남는지 규격으로 확인한다.

## 3. 이해를 돕는 사례

1. clock gating 상태에서 synchronous reset을 assert하면 대상 domain이 clock edge를 받지 않아 기대 상태로 즉시 초기화되지 않을 수 있다.
2. warm reset만 실패하고 cold boot는 성공한다면 retained 상태·초기화 누락·reset dependency를 우선 가설로 둔다.
3. PLL lock 신호가 올라오기 전에 장치를 release하면 접근이 실패할 수 있다. 단순 지연 추가로 개선되더라도 근본 readiness 조건을 확인해야 한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- clock source/frequency, gate state, lock, reset assertion/deassertion, ready 및 최초 MMIO access의 시간 순서를 분리한다.
- reset 시 데이터 보존 요구, DMA 정지 및 다른 domain과의 handshake 규칙을 확인한다.

## 5. 스스로 설명하기

**질문:** 리셋을 길게 걸면 모든 reset bug가 해결되는가?

**답:** 아니다. clock 유효성, release 동기화, domain dependency, retention 및 outstanding 요청 정리 문제는 길이만으로 해결되지 않는다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [18-power-thermal](18-power-thermal.md) · [19-cdc-rdc](19-cdc-rdc.md) · [48-error-recovery](48-error-recovery.md)

- [AMD Zynq-7000 TRM](https://docs.amd.com/r/en-US/ug585-zynq-7000-SoC-TRM)
- [Linux clock framework](https://docs.kernel.org/driver-api/clk.html)

[전체 개념 목차](README.md)
