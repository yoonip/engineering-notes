# 103. System Call & ioctl ABI — 사용자·커널 경계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

system call은 사용자 프로그램이 kernel service를 요청하는 진입 interface다. ioctl은 file descriptor를 통해 device-specific 제어 명령 등을 전달할 수 있는 interface로, 장기 ABI 호환성과 입력 검증이 중요하다.

## 2. 내부 구조와 동작

```text
User argument → System call entry → VFS/ioctl dispatch → Validate/copy → Driver operation → Return/errno
```

- ioctl command는 규약에 따라 type, number, direction, size 등을 표현할 수 있다. _IO/_IOR/_IOW/_IOWR의 의미와 기존 ABI 호환성을 고려한다.
- user pointer는 불신 입력으로 취급하고 적절한 uaccess API를 사용한다. length, range, integer overflow, alignment, permission 및 TOCTOU를 검토한다.
- 32-bit user process와 64-bit kernel 사이에는 pointer/long/struct layout 차이가 있을 수 있다. fixed-width field, explicit padding 및 compat 처리 여부가 중요하다.

## 3. 세 가지 이해 사례

1. 길이 0이나 maximum보다 큰 DMA request를 ioctl로 받으면 hardware로 전달하기 전에 계약에 따라 거부해야 한다.
2. struct의 long을 ABI에 그대로 쓰면 32/64-bit layout이 달라질 수 있다.
3. copy_from_user가 일부 또는 전체 copy에 실패하면 초기화되지 않은 값을 정상 명령으로 해석하지 않도록 한다.

## 4. 실무에서 보는 증거와 오류 판단

command encoding, userspace ABI, struct size/layout, pointer validation, errno 및 side effect의 원자적 처리 범위를 확인한다.

## 5. 면접에서 설명하기

**질문:** ioctl이 0을 반환하면 실제 데이터 전송도 항상 성공인가?

**답:** 아니다. 해당 ioctl이 의미하는 성공 조건이 submission인지 completion인지 API 계약을 확인해야 한다.

## 6. 관련 개념과 참고 자료

[06-linux-device-driver](06-linux-device-driver.md) · [22-compiler-toolchain](22-compiler-toolchain.md) · [74-abi-stack](74-abi-stack.md) · [102-mmap-userspace](102-mmap-userspace.md)

- <https://docs.kernel.org/driver-api/ioctl.html>
- <https://man7.org/linux/man-pages/man2/ioctl.2.html>

[전체 개념 목차](README.md)
