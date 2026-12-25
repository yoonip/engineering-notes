# 03. Bare-metal — 운영체제 없는 펌웨어

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

OS 스케줄러와 드라이버 계층 없이 CPU가 직접 하드웨어 초기화와 응용 동작을 담당하는 방식이다. 라이브러리를 사용할 수 있지만 일반적인 사용자 프로세스 실행 모델과는 다르다.

## 2. 구조와 흐름

```text
Reset handler → Stack → .data/.bss → System init → main → IRQ/event loop
```

- Startup code는 플랫폼의 reset vector, 초기 SP, 예외 테이블을 정한다. 초기화된 전역 변수의 .data는 저장 위치에서 실행 위치로 복사하고 .bss는 0으로 초기화한다.
- Linker script는 코드·데이터·스택을 실제 메모리 맵과 맞춘다. LMA(적재 주소)와 VMA(실행 주소)가 다를 수 있다.
- 메인 루프의 polling, IRQ 기반 event 처리, watchdog과 timeout은 진행 보장을 위해 사용한다. ISR에서는 긴 blocking 동작을 피하고 공유 상태 동기화를 고려한다.

## 3. 이해를 돕는 사례

1. 초기값 7인 전역 변수가 RAM에서 엉뚱하면 main 알고리즘보다 startup의 .data 복사 범위가 원인일 수 있다.
2. 인터럽트 핸들러가 끝나지 않아 메인 루프가 실행되지 않으면 pending source와 acknowledge 처리, 우선순위를 살핀다.
3. MMIO ready bit를 무한히 기다리면 장치 결함뿐 아니라 clock/reset 누락으로 전체 시스템이 멈춘 것처럼 보인다. timeout은 진단 경계를 만든다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 리셋 후 최초 PC/SP, 링커 맵, .data/.bss 상태를 대조한다. 스택이 초기화되지 않은 상태에서 C 함수 호출을 가정하지 않는다.
- OS 없이 동작한다는 사실은 메모리 장벽·원자성·전력 초기화가 불필요하다는 뜻이 아니다.

## 5. 스스로 설명하기

**질문:** 왜 main이 첫 실행 함수가 아닌가?

**답:** CPU는 reset vector의 코드부터 시작한다. C 언어 실행 환경과 스택·전역 데이터가 준비된 후 main으로 진입한다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [21-elf-linker](21-elf-linker.md) · [17-clock-reset](17-clock-reset.md) · [26-rtos](26-rtos.md)

- [Arm CMSIS 문서](https://arm-software.github.io/CMSIS_6/latest/Core/index.html)
- [GNU ld manual](https://sourceware.org/binutils/docs/ld/)

[전체 개념 목차](README.md)
