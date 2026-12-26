# 132. PCIe TLP·DLLP — 패킷 계층과 전달

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe의 transaction layer는 memory/configuration/I/O request, completion 등을 표현하는 TLP를 처리한다. 전통적인 non-Flit data link layer는 DLLP 등의 link-level control과 오류 검출·재전송을 처리한다. 세대와 Flit mode에 따라 표현이 달라진다.

## 2. 내부 구조와 동작

```text
Transaction request → TLP header/payload → Link layer control / integrity → Physical link → Receiver
```

- TLP header에는 transaction 종류, address 또는 routing/ID 정보, length, tag 등 종류별 field가 있다. header 형식과 prefix, byte enable, attribute를 구분한다.
- non-Flit mode에서는 sequence number와 LCRC 등 link-level mechanism, ACK/NAK 및 replay를 이해한다. PCIe 6.0 Flit mode의 구조와 동일하다고 가정하지 않는다.
- MPS(Max Payload Size), MRRS(Max Read Request Size), completion 분할 및 alignment 제한은 효율과 동시 요청 수에 영향을 준다.

## 3. 세 가지 이해 사례

1. 256-byte payload를 보내는 write는 header, link/physical overhead가 추가되므로 wire에서 정확히 256 byte만 사용하는 것은 아니다.
2. 하나의 Memory Read Request가 여러 Completion TLP로 분할될 수 있어 completion byte count와 offset을 검증해야 한다.
3. link replay가 발생해도 upper-layer request가 중복 실행되었다고 바로 판단하지 않는다.

## 4. 실무에서 보는 증거와 오류 판단

TLP type, requester/completer ID, tag, address, length, byte enable, completion status, link error 및 generation/mode를 확인한다.

## 5. 면접에서 설명하기

**질문:** TLP와 DLLP는 같은 packet인가?

**답:** 아니다. TLP는 transaction 내용을, 전통적 DLLP는 링크 제어 기능을 표현한다. 세대별 encoding 차이도 확인한다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [133-pcie-completions](133-pcie-completions.md) · [135-pcie-flow-replay](135-pcie-flow-replay.md) · [140-pcie-bandwidth](140-pcie-bandwidth.md)

- <https://pcisig.com/specifications>
- <https://pcisig.com/faq>

[전체 개념 목차](README.md)
