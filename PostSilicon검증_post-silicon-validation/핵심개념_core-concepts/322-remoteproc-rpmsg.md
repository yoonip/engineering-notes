# 322. Remoteproc & RPMsg — 이종 코어의 firmware와 통신

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

remoteproc framework는 지원 platform에서 remote processor의 firmware loading 및 start/stop 등의 lifecycle 관리를 돕는다. RPMsg는 remote processor 또는 실행 환경 간 message channel을 제공하는 framework이며 shared memory와 notification 구조가 함께 사용될 수 있다.

## 2. 내부 구조와 동작

```text
Host Linux → Remoteproc firmware/resources → Remote core boot → Shared queues/notification → RPMsg endpoints
```

- resource table 등은 지원 firmware가 memory, trace, virtio resource 등을 기술하는 데 활용될 수 있다. address translation 및 reserved memory 범위를 확인한다.
- remoteproc은 remote CPU의 lifecycle, RPMsg는 message exchange에 주로 관련된다. start 성공과 실제 channel 생성/remote service readiness는 별개다.
- crash/recovery 시 shared buffer, vring, old endpoint, pending messages 및 remote firmware reset epoch를 정리해야 한다. cache coherency와 ordering은 platform 계약을 따른다.

## 3. 세 가지 이해 사례

1. remote core가 boot log를 출력해도 RPMsg name service 또는 endpoint handshake가 정상인지 별도 확인한다.
2. shared vring 주소가 양쪽에서 다르게 해석되면 message 전송이 실패할 수 있다.
3. remote core만 reset되면 host의 이전 message ID와 buffer ownership이 stale 상태로 남을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

firmware/resource table, reserved memory, remote core state, channel/endpoint ID, shared queue/notification, message sequence, reset epoch 및 crash log를 연결한다.

## 5. 면접에서 설명하기

**질문:** remoteproc과 RPMsg는 같은 기능인가?

**답:** 아니다. remote processor의 lifecycle 관리와 processor 간 message communication이라는 차이가 있다.

## 6. 관련 개념과 참고 자료

[28-ipc-shared-memory](28-ipc-shared-memory.md) · [51-qemu](51-qemu.md) · [93-firmware-update](93-firmware-update.md) · [294-transaction-identity-epoch](294-transaction-identity-epoch.md)

- <https://docs.kernel.org/staging/remoteproc.html>
- <https://docs.kernel.org/staging/rpmsg.html>

[전체 개념 목차](README.md)
