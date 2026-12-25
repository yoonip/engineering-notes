# 54. Linux Kernel Testing — KUnit·kselftest·LTP

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

커널 내부 함수, 사용자 공간과 커널의 interface, 시스템 수준 동작을 서로 다른 범위에서 검증하는 방법이다. KUnit, kselftest, Linux Test Project는 역할과 실행 환경이 다르다.

## 2. 구조와 흐름

```text
Requirement → Unit/interface/system test → Test oracle → PASS/FAIL/SKIP → Regression analysis
```

- KUnit은 kernel space의 white-box 단위 시험에 적합하며 내부 함수·자료구조 등을 제어된 환경에서 확인할 수 있다.
- kselftest는 일반적으로 사용자 공간에서 커널 기능과 interface를 검증하는 테스트들의 집합이며 일부 시험에는 kernel module 또는 특정 설정·권한이 필요하다.
- LTP는 Linux의 기능·시스템 호출·신뢰성 등에 대한 폭넓은 테스트를 제공하는 별도 프로젝트다. 각 suite의 지원 범위, prerequisites, skip 및 failure 의미를 확인한다.

## 3. 이해를 돕는 사례

1. 주소 범위를 판단하는 순수 helper 함수는 KUnit으로 경계값을 검증하는 것이 적합할 수 있다.
2. syscall이 잘못된 argument에 예상 errno를 반환하는지는 사용자 공간 테스트를 통해 확인할 수 있다.
3. 특정 driver가 없는 virtual machine에서 test가 skip되면 해당 driver 기능이 PASS한 것이 아니다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- kernel revision/config, architecture, test suite/case, 환경·권한·dependency, exit status, log 및 expected result를 구분한다.
- 단위 시험 통과와 실제 장치의 MMIO, DMA, IRQ 동작을 혼용하지 않는다.

## 5. 스스로 설명하기

**질문:** KUnit과 kselftest가 같은 목적의 도구인가?

**답:** 둘 다 커널 검증에 활용되지만 KUnit은 커널 내부 단위 검증, kselftest는 주로 커널과 외부 interface 및 기능 검증에 초점을 둔다.

## 6. 관련 개념과 참고 자료

[05-linux-kernel](05-linux-kernel.md) · [06-linux-device-driver](06-linux-device-driver.md) · [51-qemu](51-qemu.md) · [61-validation-framework](61-validation-framework.md)

- [Linux Kernel Testing Guide](https://docs.kernel.org/dev-tools/testing-overview.html)
- [KUnit](https://docs.kernel.org/dev-tools/kunit/index.html)
- [kselftest](https://docs.kernel.org/dev-tools/kselftest.html)
- [LTP documentation](https://linux-test-project.readthedocs.io/)

[전체 개념 목차](README.md)
