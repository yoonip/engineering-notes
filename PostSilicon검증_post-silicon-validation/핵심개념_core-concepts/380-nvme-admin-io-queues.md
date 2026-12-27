# 380. NVMe Admin & I/O Queues — 관리 명령과 데이터 명령

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

NVMe controller는 관리 기능을 위한 Admin command set/queue와 namespace 데이터 접근을 위한 I/O command set/queue 등을 제공한다. queue 생성과 controller initialization은 정상 storage read/write 이전의 중요한 checkpoint다.

## 2. 내부 구조와 동작

```text
Controller initialization → Admin SQ/CQ → Identify/configure → Create I/O queues → Submit storage I/O → Completion
```

- Admin queue는 identify, feature 관리, I/O queue 구성 등 규격에 정의된 관리 operation에 사용된다. 일반 I/O queue와 command opcode space 및 lifecycle이 다를 수 있다.
- SQ/CQ의 entry format, queue ID, command ID, head/tail 및 phase tag는 올바른 completion matching에 필요하다.
- 지원 namespace, queue count/depth, interrupt vector 및 memory mapping을 확인한다. admin command의 성공이 모든 namespace의 read/write 기능을 보장하지 않는다.

## 3. 세 가지 이해 사례

1. controller identify가 정상이어도 I/O queue creation이 자원 제한으로 실패할 수 있다.
2. 같은 CID 숫자가 다른 SQ에서 사용되면 queue identity와 함께 matching해야 한다.
3. admin command timeout과 namespace read timeout은 서로 다른 동작 구간에서 발생할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

controller ready state, command set, queue IDs/depth, command ID, phase/head/tail, completion status, namespace 및 actual I/O integrity를 확인한다.

## 5. 면접에서 설명하기

**질문:** Admin queue와 I/O queue는 항상 같은 command를 받는가?

**답:** 아니다. 각 queue 및 command set의 규격상 역할과 허용 command를 확인해야 한다.

## 6. 관련 개념과 참고 자료

[57-nvme](57-nvme.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md) · [251-block-mq](251-block-mq.md) · [294-transaction-identity-epoch](294-transaction-identity-epoch.md)

- <https://nvmexpress.org/specifications/>

[전체 개념 목차](README.md)
