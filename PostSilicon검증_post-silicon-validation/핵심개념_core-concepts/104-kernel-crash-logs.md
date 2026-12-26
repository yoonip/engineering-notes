# 104. Kernel Crash & Logs — Oops·Panic·pstore·kdump

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

kernel log는 driver와 subsystem에서 발생한 사건을 기록한다. Oops는 kernel fault report, panic은 일반적으로 시스템이 정상 진행할 수 없는 상태에서 중단하는 동작이다. crash 정보의 보존 방식과 원인 추론을 구분한다.

## 2. 내부 구조와 동작

```text
Event / fault → printk + stack trace → Oops/panic policy → Persistent log or crash dump → Offline analysis
```

- printk level, timestamp, ring buffer 및 console 출력은 관측 조건에 영향을 준다. 사용자 공간 log와 kernel log의 시간 기준이 다를 수 있다.
- Oops의 PC, call trace, registers, fault address, taint 및 module 정보를 활용한다. 첫 오류 이후 발생한 secondary failure를 원인으로 혼동하지 않는다.
- pstore/ramoops는 지원 구성에서 reset 이후 일부 log를 보존할 수 있다. kdump는 crash kernel과 예약 memory를 이용해 dump를 수집하는 방식이다.

## 3. 세 가지 이해 사례

1. NULL dereference call trace와 I/O external abort의 syndrome은 다른 종류의 원인 증거다.
2. panic 후 log가 없으면 오류가 없다는 의미가 아니라 persistence/console 조건 때문에 유실되었을 수 있다.
3. symbol 주소를 함수명으로 해석할 때 실행 kernel/module과 정확히 일치하는 debug symbols가 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

최초 log, kernel revision/config, PC/stack/register, module list, taint, crash dump 및 reset reason을 보존한다.

## 5. 면접에서 설명하기

**질문:** Oops와 panic은 항상 동시에 발생하는가?

**답:** 아니다. Oops 이후의 처리는 kernel 정책과 상태에 따라 달라지고 panic은 시스템 중단을 의미하는 별도 동작이다.

## 6. 관련 개념과 참고 자료

[05-linux-kernel](05-linux-kernel.md) · [75-exception-syndrome](75-exception-syndrome.md) · [43-debug-jtag](43-debug-jtag.md) · [174-first-failure](174-first-failure.md)

- <https://docs.kernel.org/admin-guide/bug-hunting.html>
- <https://docs.kernel.org/admin-guide/ramoops.html>
- <https://docs.kernel.org/admin-guide/kdump/kdump.html>

[전체 개념 목차](README.md)
