# 02. Arm Architecture — ARM 프로세서 구조

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

ISA(Instruction Set Architecture)는 소프트웨어에 보이는 명령·레지스터·예외·메모리 모델의 계약이다. Cortex-A9/A72/M7은 이를 서로 다른 형태로 구현한 코어다. ISA와 파이프라인·캐시 같은 구현 세부는 분리한다.

## 2. 구조와 흐름

```text
Instruction → Fetch/Decode → Execute → Architectural state → Exception/Memory
```

- A-profile은 운영체제와 가상 메모리 중심, M-profile은 MCU와 빠른 예외 처리 중심, R-profile은 실시간·신뢰성 요구를 지향한다. 세 프로파일의 레지스터와 실행 모드는 동일하지 않다.
- Armv7-A는 AArch32의 모드(CPSR 등)를 사용한다. Armv8-A의 AArch64에서는 X0~X30, PC, PSTATE 및 EL0~EL3 개념을 사용하되 모든 EL이 구현되는 것은 아니다. M-profile은 Thread/Handler mode와 MSP/PSP 등이 핵심이다.
- 예외는 실행 문맥을 저장하고 정해진 벡터로 제어권을 이동시킨다. synchronous exception과 IRQ/FIQ 등 비동기 사건을 구분하고 PC·fault syndrome·address 정보를 분석한다.

## 3. 이해를 돕는 사례

1. AArch64에서 사용자 코드가 허용되지 않는 시스템 레지스터를 읽으면 설정에 따라 trap이 발생할 수 있다. 명령어 자체와 권한을 구분한다.
2. Cortex-M에서 예외 진입 시 hardware stacking이 이루어지고 Handler mode로 전환된다. A-profile의 예외 문맥 저장 방식과 동일하지 않다.
3. 같은 C 코드라도 타깃 ABI가 다르면 포인터 크기와 호출 규칙이 달라진다. 32-bit/64-bit 바이너리를 혼용할 수 없는 이유다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 예외 벡터 주소, 실행 상태, 레지스터 덤프, 명령어와 권한 조건을 함께 확인한다.
- ISA 차이와 개별 SoC의 레지스터 맵 차이를 혼동하지 않는다.

## 5. 스스로 설명하기

**질문:** ARMv7과 Cortex-A9는 같은 말인가?

**답:** ARMv7-A는 아키텍처 규격, Cortex-A9는 그 규격을 구현한 특정 CPU 코어다.

## 6. 관련 개념과 참고 자료

[03-bare-metal](03-bare-metal.md) · [09-mmu-iommu](09-mmu-iommu.md) · [11-interrupt](11-interrupt.md) · [12-memory-ordering](12-memory-ordering.md)

- [Arm Architecture](https://developer.arm.com/Architectures)
- [Arm documentation](https://developer.arm.com/documentation)

[전체 개념 목차](README.md)
