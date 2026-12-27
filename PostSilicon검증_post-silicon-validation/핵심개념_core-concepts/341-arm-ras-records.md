# 341. Arm RAS Extensions — 오류 record와 exception reporting

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Arm architecture의 지원 RAS extension은 hardware error를 표현하고 관리하는 architecture-level mechanism을 제공할 수 있다. error record, exception/reporting 경로, severity와 address/context validity를 구분하며 SoC별 error collection 구현을 확인한다.

## 2. 내부 구조와 동작

```text
Hardware component error → Architecture/platform error record → Interrupt/exception or firmware report → OS handling
```

- 지원 RAS implementation에서는 error status, address, miscellaneous information 및 record selection 등 architecture-defined register가 존재할 수 있다. feature/version과 privilege 조건에 따라 구체적인 register를 확인한다.
- corrected, deferred 또는 uncorrected error의 의미와 exception delivery, error synchronization은 architecture 및 platform policy에 따른다. AArch64 SError 등을 모든 memory 오류와 1:1 연결하지 않는다.
- firmware-first reporting, OS-native handling, EDAC 및 device error log의 ownership을 구분한다. valid bit 및 overflow/record loss를 고려한다.

## 3. 세 가지 이해 사례

1. 가상 error record의 address-valid flag가 false라면 raw address field 값만으로 failing location을 특정하지 않는다.
2. corrected error가 누적되어도 application이 즉시 crash하지 않을 수 있으며 health monitoring에는 중요한 evidence다.
3. asynchronous error에서 보고된 PC와 실제 faulting transaction이 정확히 일치하지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

architecture/feature version, error source/record identity, status/severity/validity, address/context, exception/firmware delivery 및 first error history를 기록한다.

## 5. 면접에서 설명하기

**질문:** SError exception이 발생하면 무조건 현재 C 명령의 memory access가 원인인가?

**답:** 아니다. 오류 전달의 동기성 및 architecture/platform reporting 조건에 따라 발생 원인과 보고 시점이 다를 수 있다.

## 6. 관련 개념과 참고 자료

[75-exception-syndrome](75-exception-syndrome.md) · [65-ras](65-ras.md) · [324-apei-cper](324-apei-cper.md) · [325-linux-memory-failure](325-linux-memory-failure.md)

- <https://developer.arm.com/documentation>
- <https://docs.kernel.org/admin-guide/RAS/main.html>

[전체 개념 목차](README.md)
