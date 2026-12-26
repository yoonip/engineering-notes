# 92. PSCI & SMCCC — 펌웨어 호출과 CPU 전원 관리

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PSCI(Power State Coordination Interface)는 지원되는 Arm 시스템에서 OS 등이 CPU on/off, suspend, system reset 등의 전원 관련 firmware 기능을 표준 interface로 요청하는 규격이다. SMCCC는 SMC/HVC 호출의 규약을 정의한다.

## 2. 내부 구조와 동작

```text
OS/hypervisor → SMC or HVC invocation → Firmware service → Platform power controller → Return/status
```

- SMCCC의 function ID와 argument/return convention을 지킨다. SMC instruction 자체가 모든 서비스를 의미하는 것은 아니다.
- PSCI CPU_ON은 target CPU와 entry/context를 지정하는 interface로, 실제 secondary core release 절차는 platform firmware가 수행한다.
- PSCI version/features와 power state encoding, conduit(SMC/HVC)는 플랫폼 설명 및 규격에 따라 달라진다. 잘못된 호출이나 unsupported state는 오류를 반환할 수 있다.

## 3. 세 가지 이해 사례

1. SMP Linux에서 secondary CPU가 online되지 않으면 PSCI return, CPU ID, entry address 및 reset/clock 상태를 분리한다.
2. CPU suspend 뒤 복귀가 실패할 때 context retention, wake source, firmware callback 및 OS resume path를 확인한다.
3. 정의되지 않은 function ID의 반환값을 정상 완료로 취급하면 상위 software가 잘못된 상태를 진행할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

PSCI/SMCCC revision, conduit, call ID, input/output registers, target affinity 및 firmware/OS 로그를 대응시킨다.

## 5. 면접에서 설명하기

**질문:** PSCI와 SMC는 같은 것인가?

**답:** 아니다. PSCI는 전원 관련 서비스 규격이고 SMC는 지원되는 서비스 호출에 이용될 수 있는 instruction이다.

## 6. 관련 개념과 참고 자료

[30-trustzone-tfa](30-trustzone-tfa.md) · [27-multicore-smp](27-multicore-smp.md) · [17-clock-reset](17-clock-reset.md) · [107-runtime-pm](107-runtime-pm.md)

- <https://developer.arm.com/documentation>
- <https://trustedfirmware-a.readthedocs.io/>

[전체 개념 목차](README.md)
