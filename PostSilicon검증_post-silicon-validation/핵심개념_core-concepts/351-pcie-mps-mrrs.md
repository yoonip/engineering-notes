# 351. PCIe MPS·MRRS·Tags — 패킷 크기와 동시 읽기

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Max Payload Size(MPS)는 지원되는 PCIe TLP payload size의 설정과 관련되고 Max Read Request Size(MRRS)는 memory read request의 크기 제한을 표현한다. outstanding tag와 completion 처리 조건은 실제 throughput에 영향을 준다.

## 2. 내부 구조와 동작

```text
Requester packetization → MPS/MRRS constraints → TLPs across fabric → Completion chunks → Tag matching
```

- MPS와 MRRS는 별도 설정이며 path의 capability 및 system policy에 맞아야 한다. read request의 크기가 completion packet 하나의 payload 크기와 같을 필요는 없다.
- read request는 여러 completion으로 분할될 수 있고 request tag, byte count, address alignment 및 completion boundary 규칙에 따라 matching해야 한다.
- 작은 packet overhead와 큰 request의 queue/latency tradeoff, outstanding tag/resource 제한 및 flow-control credit를 고려한다. 임의의 설정 변경이 무조건 안전하거나 효율적이지는 않다.

## 3. 세 가지 이해 사례

1. 가상의 1024-byte read request가 256-byte completion 네 개로 응답될 수 있는 구조에서는 각각의 completion과 전체 byte count를 확인한다.
2. payload size가 작으면 header/packet overhead 비율이 높아질 수 있다.
3. outstanding read tag가 제한되면 긴 round-trip latency를 충분히 숨기지 못해 link theoretical capacity보다 낮은 throughput이 나타날 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

configured/capability MPS/MRRS, topology, TLP/completion lengths, tags, outstanding depth, credits, measured throughput 및 error status를 비교한다.

## 5. 면접에서 설명하기

**질문:** MRRS를 크게 설정하면 모든 read가 동일 크기의 completion 한 개로 오는가?

**답:** 아니다. completion 분할 및 payload 제한은 별도 규칙을 따른다.

## 6. 관련 개념과 참고 자료

[132-pcie-tlp-dllp](132-pcie-tlp-dllp.md) · [133-pcie-completions](133-pcie-completions.md) · [135-pcie-flow-replay](135-pcie-flow-replay.md) · [289-bandwidth-bottleneck-model](289-bandwidth-bottleneck-model.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/PCI/pci.html>

[전체 개념 목차](README.md)
