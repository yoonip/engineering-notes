# 95. Linux Boot Stages — 커널 시작부터 사용자 공간

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux 부팅은 firmware handoff, architecture 초기화, memory/interrupt/timekeeping 구성, kernel initcall, root filesystem 및 PID 1의 시작으로 이어지는 과정이다. 구체적인 단계와 순서는 target/config에 따른다.

## 2. 내부 구조와 동작

```text
Firmware loads kernel + DT/ACPI → Arch entry → start_kernel/initcalls → Mount root → Execute init
```

- architecture boot protocol은 entry mode, register argument, image placement, DTB 또는 firmware 정보의 전달 조건을 정의한다.
- early console과 일반 console은 초기화 시점이 다르다. log가 끊기는 지점은 실행 중단 또는 console 전환 문제일 수 있다.
- built-in driver는 kernel initcall에 포함될 수 있고 module은 이후 로드될 수 있다. initcall failure와 root mount failure 및 userspace service failure를 구분한다.

## 3. 세 가지 이해 사례

1. kernel decompress 또는 entry 직후 로그가 없으면 image placement, entry state, console 설정, memory map을 나눠 확인한다.
2. initcall 하나에서 timeout이 반복되면 dependency가 준비되지 않았거나 장치가 응답하지 않는 구간을 찾는다.
3. PID 1 실행 후 서비스가 시작하지 않는다면 kernel 초기화 실패와 user-space dependency 오류를 구분한다.

## 4. 실무에서 보는 증거와 오류 판단

kernel command line, DTB/ACPI, earlycon 및 console, initcall log, root mount, init binary 및 service log의 시간 순서를 연결한다.

## 5. 면접에서 설명하기

**질문:** Linux banner가 보이면 Linux 부팅 완료인가?

**답:** 아니다. root filesystem과 PID 1, 요구되는 서비스까지 준비되었는지 판정 기준에 따라 확인해야 한다.

## 6. 관련 개념과 참고 자료

[01-bootloader](01-bootloader.md) · [05-linux-kernel](05-linux-kernel.md) · [24-root-filesystem](24-root-filesystem.md) · [104-kernel-crash-logs](104-kernel-crash-logs.md)

- <https://docs.kernel.org/arch/arm64/booting.html>
- <https://docs.kernel.org/admin-guide/kernel-parameters.html>

[전체 개념 목차](README.md)
