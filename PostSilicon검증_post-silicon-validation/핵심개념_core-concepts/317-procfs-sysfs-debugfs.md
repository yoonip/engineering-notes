# 317. procfs·sysfs·debugfs·tracefs — Linux 관측 인터페이스

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux는 여러 virtual filesystem을 통해 process/system 정보, device model, debugging 및 tracing 기능을 제공한다. 파일 이름이 비슷해도 각 filesystem의 목적과 ABI 안정성, 접근 권한 및 read/write 의미가 다르다.

## 2. 내부 구조와 동작

```text
Kernel internal state → Virtual filesystem representation → User read/write/query → Diagnostic interpretation
```

- procfs는 process 및 일부 system information을, sysfs는 kernel object/device 및 attribute를 표현하는 데 사용된다. 실제 interface의 의미는 ABI 문서를 확인한다.
- debugfs는 개발·debug를 위한 interface로 stable user ABI를 일반적으로 보장하지 않는다. tracefs는 tracing configuration과 결과 접근에 활용된다.
- virtual file read는 hardware 또는 software state의 snapshot/formatting을 수행할 수 있다. 일부 write는 설정 변경이나 side effect를 발생시키므로 단순 일반 파일처럼 다루지 않는다.

## 3. 세 가지 이해 사례

1. sysfs에서 driver symlink가 존재한다는 사실은 binding evidence지만 payload integrity PASS를 의미하지 않는다.
2. procfs interrupt count와 device counter는 서로 다른 event/집계 범위를 가질 수 있다.
3. debugfs 경로가 없는 경우 kernel config, driver support 및 mount 상태를 검토하고 장치 결함으로 바로 분류하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

filesystem/interface name, kernel version/config, documented ABI, privilege, snapshot semantics, driver binding, read/write side effect 및 observation time을 확인한다.

## 5. 면접에서 설명하기

**질문:** sysfs와 debugfs는 모두 stable ABI인가?

**답:** 아니다. sysfs의 개별 ABI 문서를 확인해야 하며 debugfs는 일반적으로 안정된 user ABI를 보장하지 않는다.

## 6. 관련 개념과 참고 자료

[05-linux-kernel](05-linux-kernel.md) · [96-driver-probe-defer](96-driver-probe-defer.md) · [105-kernel-tracing](105-kernel-tracing.md) · [286-performance-counters-wrap](286-performance-counters-wrap.md)

- <https://docs.kernel.org/filesystems/sysfs.html>
- <https://docs.kernel.org/filesystems/proc.html>
- <https://docs.kernel.org/filesystems/debugfs.html>

[전체 개념 목차](README.md)
