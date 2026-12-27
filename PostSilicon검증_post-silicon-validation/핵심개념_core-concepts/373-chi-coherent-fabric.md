# 373. AMBA CHI — coherent fabric의 요청·응답·snoop

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AMBA CHI(Coherent Hub Interface)는 cache-coherent SoC interconnect를 위한 protocol 계열이다. AXI/ACE와 달리 protocol-defined nodes 및 packetized channel 구조를 사용하며 실제 network topology와 규격 version을 확인해야 한다.

## 2. 내부 구조와 동작

```text
Requester node → Home node / coherent fabric → Snoop other nodes or access memory → Data/response
```

- CHI의 request, response, snoop 및 data channel은 서로 다른 protocol traffic을 표현한다. Home Node와 Request Node 등의 역할은 지원 node type과 transaction에 따라 다르다.
- coherence ownership, snoop response, data forwarding, completion 및 ordering의 의미를 transaction type별로 구분한다. 하나의 response가 모든 data arrival를 의미한다고 가정하지 않는다.
- credit/flow control, transaction identity, routing 및 shared resource congestion을 함께 고려한다. 구현된 protocol version과 feature가 중요하다.

## 3. 세 가지 이해 사례

1. 다른 core cache가 최신 dirty data를 가지고 있다면 coherent read는 필요한 snoop/data response를 통해 최신 값을 제공해야 한다.
2. request와 data/response가 별도 channel을 사용하면 단순 cycle별 1:1 matching으로 oracle를 작성하기 어렵다.
3. 같은 address에 대한 여러 requester의 경쟁은 ownership과 ordering rule에 따라 분석해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

node identity, transaction opcode/ID, address, cache state, request/snoop/data/response sequence, credit 및 completion contract를 확인한다.

## 5. 면접에서 설명하기

**질문:** CHI와 CXL은 같은 coherency protocol인가?

**답:** 아니다. 모두 coherence 관련 기능을 제공할 수 있지만 적용 계층, transport 및 transaction 규칙이 다르다.

## 6. 관련 개념과 참고 자료

[60-cxl-rdma-noc](60-cxl-rdma-noc.md) · [82-coherence-protocols](82-coherence-protocols.md) · [126-ace-acp](126-ace-acp.md) · [127-noc-qos](127-noc-qos.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
