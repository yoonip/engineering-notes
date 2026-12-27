# 327. PID 1 & systemd — 사용자 공간 서비스의 준비 조건

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux의 PID 1은 user-space 초기화와 process/service lifecycle에서 특별한 역할을 하는 최초 init process다. systemd는 여러 배포판에서 사용하는 init/service manager 구현 중 하나이며 kernel boot completion과 application readiness를 구분해야 한다.

## 2. 내부 구조와 동작

```text
Kernel mounts root → Execute PID 1 → Resolve service dependencies → Start units → Application readiness
```

- systemd unit의 ordering dependency(Before/After)와 requirement dependency(Requires/Wants 등)는 서로 다른 관계를 표현한다. 시작 순서만으로 service 기능의 준비가 보장되지 않는다.
- service type, readiness notification, socket activation 및 restart policy는 application lifecycle과 관련된다. process가 시작된 것과 I/O endpoint가 실제 사용 가능해진 것을 구분한다.
- journal의 boot ID, service logs, exit status 및 restart count를 이용해 kernel/firmware/driver/user-space 실패 경계를 좁힌다.

## 3. 세 가지 이해 사례

1. kernel boot는 성공했는데 device-dependent application이 시작 실패하면 driver readiness, /dev node와 서비스 dependency를 확인한다.
2. service manager가 process를 재시작해 최종 active가 되더라도 최초 crash가 없었던 것은 아니다.
3. After= 관계가 있더라도 공급 서비스의 실제 network/device readiness 조건을 별도 구현해야 할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

boot ID, PID 1 identity, service definition/dependencies, readiness signal, exit status, restart history 및 device logs를 연결한다.

## 5. 면접에서 설명하기

**질문:** systemd의 active 상태가 hardware validation PASS인가?

**답:** 아니다. 해당 unit의 상태이며 실제 device functionality, data integrity 및 performance를 확인해야 한다.

## 6. 관련 개념과 참고 자료

[24-root-filesystem](24-root-filesystem.md) · [95-linux-boot-stages](95-linux-boot-stages.md) · [96-driver-probe-defer](96-driver-probe-defer.md) · [300-regression-result-statistics](300-regression-result-statistics.md)

- <https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html>
- <https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html>

[전체 개념 목차](README.md)
