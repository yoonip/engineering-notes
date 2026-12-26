# 82. MESI·MOESI — 일관성 프로토콜 상태

> 독립 개념 학습 · Post-Silicon Validation 심화. 예시의 조건·수치는 설명용이며 실제 보드 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

cache coherence protocol은 동일 주소의 cache line을 여러 참여자가 읽고 쓸 때 허용되는 state transition과 ownership 규칙을 제공한다. MESI/MOESI는 대표적인 설명 모델이며 실제 구현을 그대로 단정할 수 없다.

## 2. 내부 구조와 동작

```text
Read miss / write request → Snoop or directory → Ownership / data response → State transition
```

- MESI는 Modified, Exclusive, Shared, Invalid 상태를 설명한다. MOESI는 Owned 등 추가 상태를 사용하는 모델이다. 각 state의 데이터 공급·writeback 책임은 protocol 정의에 따른다.
- write ownership을 얻기 위해 다른 copy를 invalidate하는 방식 또는 update 등 다양한 설계가 있다. snoop과 directory는 참여자 상태를 찾는 방법이다.
- coherence는 동일 주소의 일관성에 관한 것이며 memory consistency는 여러 주소에 대한 순서를 다룬다. non-coherent DMA master는 해당 coherence domain 외부일 수 있다.

## 3. 세 가지 이해 사례

1. Core 0과 1이 같은 line을 Shared로 보유한 뒤 Core 0이 수정하려면 쓰기 ownership 확보 및 상대 copy 처리 과정이 필요할 수 있다.
2. false sharing에서는 같은 line의 다른 word를 각 core가 수정하여 ownership 이동이 빈번해질 수 있다.
3. device가 coherence domain 밖에 있으면 CPU끼리의 일관성이 보장되어도 device가 stale 값을 읽을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

cache line address, participant, read/write ownership, snoop/response 및 memory attributes를 구분한다.

## 5. 면접에서 설명하기

**질문:** MESI가 있으면 모든 DMA device가 coherent인가?

**답:** 아니다. 실제 device 연결 경로, coherence 지원 및 mapping 정책에 따라 달라진다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [12-memory-ordering](12-memory-ordering.md) · [81-cache-mapping](81-cache-mapping.md) · [126-ace-acp](126-ace-acp.md)

- <https://developer.arm.com/Architectures>
- <https://docs.kernel.org/core-api/dma-api-howto.html>

[전체 개념 목차](README.md)
