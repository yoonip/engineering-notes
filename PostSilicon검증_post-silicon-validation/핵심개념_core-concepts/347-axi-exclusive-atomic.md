# 347. AXI Exclusive & Atomic Transactions — 경쟁 접근의 조건부 갱신

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

exclusive access는 특정 memory 위치의 읽기 이후 조건부 쓰기를 통해 경쟁 접근을 감지할 수 있도록 하는 transaction mechanism이다. AXI의 exclusive transaction과 지원 protocol의 atomic operation은 CPU 언어-level atomic과 관련되지만 동일한 interface가 아니다.

## 2. 내부 구조와 동작

```text
Exclusive read → Monitor tracks address/context → Exclusive write → Success/failure response → Software retry if required
```

- exclusive monitor의 granularity, requester identity, address 및 interference 조건은 protocol 및 implementation에 따라 달라진다. reservation이 항상 유지된다고 가정하지 않는다.
- exclusive write의 response는 실제 conditional update가 성공했는지를 해석하는 데 중요하다. unsupported target 및 일반 access response의 차이를 규격에서 확인한다.
- coherent interconnect의 atomic transaction 지원 여부, atomicity, memory ordering 및 CPU instruction의 lowering은 각각 확인해야 한다. software lock/atomic API의 요구를 device가 자동 충족하는 것은 아니다.

## 3. 세 가지 이해 사례

1. CPU A가 값을 읽은 뒤 CPU B가 해당 위치를 갱신한 상황에서는 A의 conditional update가 실패할 수 있어 성공 여부를 확인해야 한다.
2. exclusive read가 성공했어도 그 사이 monitor condition이 깨지면 write가 성공한다고 가정할 수 없다.
3. exclusive operation의 retry가 계속 실패하면 contention, unsupported route, address attribute 및 progress 요구를 조사한다.

## 4. 실무에서 보는 증거와 오류 판단

exclusive/atomic operation type, address/size/alignment, requester ID, monitor scope, response, competing accesses 및 ordering semantics를 확인한다.

## 5. 면접에서 설명하기

**질문:** Exclusive read가 끝나면 다음 write는 반드시 성공하는가?

**답:** 아니다. conditional write의 성공은 monitor 및 경쟁 접근 조건에 달려 있다.

## 6. 관련 개념과 참고 자료

[85-atomics-exclusive](85-atomics-exclusive.md) · [12-memory-ordering](12-memory-ordering.md) · [125-axi-responses](125-axi-responses.md) · [126-ace-acp](126-ace-acp.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
