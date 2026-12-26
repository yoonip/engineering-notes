# 133. Posted·Non-Posted·Completion — PCIe 요청의 완료 의미

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe transaction은 요청 종류에 따라 별도 completion을 요구하지 않는 posted request와 completion을 기다리는 non-posted request로 구분된다. 완료 표시의 의미와 시스템 ordering을 이해해야 MMIO와 DMA의 race를 분석할 수 있다.

## 2. 내부 구조와 동작

```text
Posted write → Fabric accepts/forwards | Non-posted read → Target → Completion with data/status
```

- Memory Write는 일반적으로 posted request이고 Memory Read는 non-posted request로 completion을 요구한다. configuration request도 규격의 completion 규칙을 따른다.
- non-posted request는 requester ID와 tag 등으로 응답을 매칭한다. multiple completion, unsupported request, completer abort 및 timeout 등을 구분한다.
- posted write가 software instruction 수준에서 종료되어도 endpoint의 실제 side effect가 완료되었다는 보장은 아니다. 필요한 flush/readback 및 ordering은 device·OS 계약을 따른다.

## 3. 세 가지 이해 사례

1. MMIO doorbell write 뒤 즉시 상태를 확인할 때 posted write와 read의 순서, readback register의 부작용을 고려한다.
2. read 1024 byte에 대해 두 개 이상의 completion을 받을 수 있으므로 tag, byte count 및 lower address를 매칭한다.
3. completion timeout은 요청이 발행됐지만 규정된 응답이 관측되지 않았다는 증상이다. link, routing, target 및 reset을 나누어 본다.

## 4. 실무에서 보는 증거와 오류 판단

request class, tag, requester/completer ID, outstanding entry, completion status/length, timeout 및 ordering attribute를 추적한다.

## 5. 면접에서 설명하기

**질문:** PCIe Memory Write에는 항상 Completion TLP가 오는가?

**답:** 아니다. 일반적인 Memory Write는 posted request이므로 별도 transaction completion이 없다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [132-pcie-tlp-dllp](132-pcie-tlp-dllp.md) · [12-memory-ordering](12-memory-ordering.md) · [137-pcie-aer-dpc](137-pcie-aer-dpc.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/driver-api/device-io.html>

[전체 개념 목차](README.md)
