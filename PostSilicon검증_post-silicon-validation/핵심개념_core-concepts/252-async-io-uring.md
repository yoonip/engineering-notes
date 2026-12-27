# 252. Asynchronous I/O & io_uring — 제출과 완료의 분리

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 예시는 개념 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

asynchronous I/O는 요청 제출과 실제 완료를 분리해 caller가 다른 작업을 수행하거나 여러 요청을 동시에 관리하도록 한다. Linux io_uring은 공유 ring 기반 submission/completion interface를 제공한다.

## 2. 내부 구조와 동작

```text
Application → Submission queue/SQE → Kernel processing → Device or software operation → Completion queue/CQE
```

- SQE는 operation 및 argument 등을 표현하고 CQE는 completion result와 user_data 등 요청 matching 정보를 제공할 수 있다. operation별 completion semantics를 확인한다.
- 등록된 buffer/file 등의 기능은 반복 setup overhead를 줄일 수 있지만 lifetime, resource limits 및 지원 조건이 있다.
- linked requests, cancellation, timeout, multishot 및 completion order의 규칙은 operation과 kernel version에 따라 다르다. 완료 전 buffer 재사용을 가정하지 않는다.

## 3. 세 가지 이해 사례

1. 두 요청을 제출한 순서대로 CQE가 도착하지 않을 수 있으므로 user_data 등으로 matching한다.
2. submission이 성공해도 이후 completion에서 I/O 오류가 반환될 수 있다.
3. cancel과 정상 completion이 경쟁할 수 있으므로 실제 반환 상태와 resource lifetime을 검토한다.

## 4. 실무에서 보는 증거와 오류 판단

kernel/API version, SQ/CQ index, opcode, request ID, completion result, buffer lifetime, queue depth, timeout 및 cancellation state를 기록한다.

## 5. 면접에서 설명하기

**질문:** io_uring은 NVMe controller가 직접 읽는 hardware queue인가?

**답:** 아니다. 사용자와 kernel 사이의 I/O interface이며 이후 block/network/device 경로를 이용할 수 있다.

## 6. 관련 개념과 참고 자료

[28-ipc-shared-memory](28-ipc-shared-memory.md) · [57-nvme](57-nvme.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md) · [251-block-mq](251-block-mq.md)

- <https://man7.org/linux/man-pages/man7/io_uring.7.html>
- <https://docs.kernel.org/block/blk-mq.html>

[전체 개념 목차](README.md)
