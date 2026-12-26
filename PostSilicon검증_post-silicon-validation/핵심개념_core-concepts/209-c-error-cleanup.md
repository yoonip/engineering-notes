# 209. Defensive C — 오류 반환·부분 초기화·정리

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

defensive systems C는 예상 가능한 resource failure, timeout, invalid input 및 부분 초기화 상태에서 명확한 오류를 반환하고 소유권을 안전하게 정리하도록 작성한다. 정상 경로만 구현하는 것과 다르다.

## 2. 내부 구조와 동작

```text
Validate input → Acquire A/B/C → Perform operation → On error unwind completed acquisitions → Return status
```

- 오류 code와 정상 output을 분리한다. 함수마다 return semantics, output initialization, cleanup responsibility 및 retry 가능성을 문서화한다.
- 여러 resource를 순차적으로 획득할 때 일부 단계가 실패할 수 있다. C에서는 cleanup label 등을 사용해 이미 성공한 단계만 역순으로 정리하는 패턴이 흔하다.
- cleanup은 resource free뿐 아니라 device quiesce, IRQ/work cancellation, DMA mapping 해제 및 다른 thread와의 동기화를 포함할 수 있다.

## 3. 세 가지 이해 사례

1. buffer allocation 성공 후 IRQ 요청이 실패하면 buffer만 정리하고 존재하지 않는 IRQ를 해제하지 않는다.
2. timeout 시 바로 buffer를 free하기 전에 hardware가 더 이상 접근하지 않는다는 계약을 확인해야 한다.
3. 함수가 오류를 반환해도 output parameter에 이전 정상 값이 남으면 caller가 오류를 무시하고 stale 데이터를 사용할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

return/error contract, acquired-state tracking, reverse cleanup, idempotency, resource lifetime, async completion 및 failure injection을 검토한다.

## 5. 면접에서 설명하기

**질문:** goto cleanup을 쓰면 무조건 나쁜 C 코드인가?

**답:** 아니다. 여러 resource의 일관된 오류 정리에 명확하게 사용될 수 있으며 label의 책임과 제어 흐름을 검토해야 한다.

## 6. 관련 개념과 참고 자료

[06-linux-device-driver](06-linux-device-driver.md) · [20-watchdog-timeout](20-watchdog-timeout.md) · [48-error-recovery](48-error-recovery.md) · [205-c-object-lifetime](205-c-object-lifetime.md)

- <https://docs.kernel.org/process/coding-style.html>
- <https://docs.kernel.org/driver-api/driver-model/index.html>

[전체 개념 목차](README.md)
