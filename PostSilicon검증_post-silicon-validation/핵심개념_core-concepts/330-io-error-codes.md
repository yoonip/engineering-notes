# 330. System Error Semantics — errno·timeout·partial completion

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

system software에서 반환 code와 오류 상태는 호출 단계가 어떤 이유로 실패했는지 전달하는 계약이다. errno, negative kernel return, hardware response/status 및 application verdict를 구분한다.

## 2. 내부 구조와 동작

```text
API call → Validate/setup → Submit operation → Completion or error → Return status/byte count → Caller interprets
```

- Linux userspace의 syscall wrapper는 일반적으로 오류 시 -1과 errno를 제공하며 kernel 내부 API는 negative errno를 반환하는 경우가 많다. API별 contract를 확인한다.
- EAGAIN은 다시 시도할 수 있는 조건을 나타낼 수 있고 EINTR는 signal interruption과 관련될 수 있다. ETIMEDOUT/EIO/EINVAL 등을 모두 같은 실패로 처리하지 않는다.
- positive short read/write는 일부 작업 완료를 나타낼 수 있다. 재시도는 이미 완료된 부분, side effect, idempotency 및 deadline을 고려해야 한다.

## 3. 세 가지 이해 사례

1. 4 KiB write 요청에서 2048 byte가 반환되면 API 계약에 따라 남은 범위를 처리해야 할 수 있다. 전체 성공으로 단정하지 않는다.
2. ENODEV는 device 없음/사용 불가 상태에 관련될 수 있으나 physical chip 불량과 동일하지 않다.
3. DMA timeout 뒤 completion이 늦게 도착할 가능성이 있으므로 단순 재제출 전에 ownership과 state를 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

API/version, return value, captured errno, completed length, hardware response/status, request ID, retry condition 및 final data oracle를 기록한다.

## 5. 면접에서 설명하기

**질문:** errno가 0이면 직전의 모든 하드웨어 작업이 성공한 것인가?

**답:** 아니다. errno는 해당 API의 오류 반환 조건에서 해석하며 device completion 및 end-to-end 결과는 별도다.

## 6. 관련 개념과 참고 자료

[20-watchdog-timeout](20-watchdog-timeout.md) · [48-error-recovery](48-error-recovery.md) · [103-ioctl-syscall-abi](103-ioctl-syscall-abi.md) · [209-c-error-cleanup](209-c-error-cleanup.md)

- <https://man7.org/linux/man-pages/man3/errno.3.html>
- <https://man7.org/linux/man-pages/man2/read.2.html>

[전체 개념 목차](README.md)
