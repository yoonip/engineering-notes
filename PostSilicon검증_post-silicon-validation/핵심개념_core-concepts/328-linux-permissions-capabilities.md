# 328. Linux Permissions & Capabilities — 테스트 도구의 접근 제어

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux는 user/group permission, capabilities, device access policy 및 추가 security mechanism을 통해 process의 권한을 관리한다. debug/validation 도구가 장치에 접근하지 못하는 원인이 hardware 결함인지 권한 제한인지 구분해야 한다.

## 2. 내부 구조와 동작

```text
Process identity/capabilities → Filesystem and device policy → Kernel access check → Authorized interface or denied error
```

- Unix mode bits와 ACL은 file access에 영향을 주며 Linux capabilities는 전통적인 root privilege를 여러 권한으로 나눈다. 실제 operation에 필요한 권한은 subsystem과 configuration에 따라 다르다.
- container/device cgroup, LSM 및 kernel lockdown 등의 정책이 device/trace/perf 접근에 추가 제약을 줄 수 있다. production debug policy도 고려한다.
- EACCES/EPERM과 ENODEV, EIO, timeout 등의 오류는 다른 원인 범주다. 권한 제한을 무조건 해제하는 것이 아니라 승인된 접근 방식과 least privilege를 사용한다.

## 3. 세 가지 이해 사례

1. perf event 접근이 거부되면 perf policy와 권한을 확인하고 CPU PMU 불량으로 단정하지 않는다.
2. 일반 사용자에서 /dev node를 열 수 없다면 mode/group 및 policy를 확인하고 실제 driver probe failure와 구분한다.
3. production system에서 debug interface가 정책적으로 제한될 수 있다. 접근 거부 자체가 의도된 정상 동작일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

process identity, requested interface, file mode/group, capability/policy, returned errno, driver/device state 및 승인된 test access 범위를 기록한다. 보안 정책 우회는 다루지 않는다.

## 5. 면접에서 설명하기

**질문:** root 권한으로 실행하면 모든 debug 및 device access가 안전하고 허용되는가?

**답:** 아니다. kernel/hardware security policy와 물리적 안전 조건, resource ownership은 별개다.

## 6. 관련 개념과 참고 자료

[43-debug-jtag](43-debug-jtag.md) · [97-kernel-modules](97-kernel-modules.md) · [233-hardware-security-lifecycle](233-hardware-security-lifecycle.md) · [318-uio-vfio](318-uio-vfio.md)

- <https://man7.org/linux/man-pages/man7/capabilities.7.html>
- <https://docs.kernel.org/admin-guide/perf-security.html>

[전체 개념 목차](README.md)
