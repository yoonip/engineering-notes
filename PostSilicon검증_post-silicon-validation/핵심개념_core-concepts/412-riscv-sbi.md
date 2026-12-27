# 412. RISC-V SBI & OpenSBI — OS와 실행 환경의 서비스 계약

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

SBI(Supervisor Binary Interface)는 RISC-V supervisor software가 실행 환경이 제공하는 platform-related service에 접근하도록 정의된 interface다. OpenSBI는 이를 구현하는 대표적인 open-source firmware 프로젝트 중 하나다.

## 2. 내부 구조와 동작

```text
S-mode OS → SBI call via specified ABI → SEE/firmware → Platform service → Status/value return
```

- SBI extension과 function ID, argument 및 return convention은 specification version에 따른다. SBI call과 일반 C function call을 동일시하지 않는다.
- timer, IPI, hart state management 및 reset 등은 지원되는 SBI extension을 통해 제공될 수 있다. feature discovery 및 fallback이 중요하다.
- boot firmware, OpenSBI, bootloader 및 Linux handoff의 역할은 platform configuration에 따라 달라진다. 모든 RISC-V system에 OpenSBI가 필수라는 뜻은 아니다.

## 3. 세 가지 이해 사례

1. secondary hart가 시작되지 않으면 OS의 요청, SBI return, hart identity 및 platform state를 구분한다.
2. 지원하지 않는 extension을 호출했을 때 정의된 error가 반환되는지 확인한다.
3. OS timer service가 준비되지 않으면 kernel banner 이후 scheduling/timer 관련 초기화가 실패할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

SBI version/extensions, firmware revision, hart ID, call argument/status, boot handoff, timer/IPI event 및 reset scope를 기록한다.

## 5. 면접에서 설명하기

**질문:** OpenSBI는 U-Boot와 같은 bootloader인가?

**답:** 아니다. SBI runtime/firmware 구현의 역할과 일반 OS bootloader의 역할은 서로 구분된다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [27-multicore-smp](27-multicore-smp.md) · [92-psci-smccc](92-psci-smccc.md) · [411-riscv-privilege-traps](411-riscv-privilege-traps.md)

- <https://github.com/riscv-software-src/opensbi>
- <https://github.com/riscv-non-isa/riscv-sbi-doc>

[전체 개념 목차](README.md)
