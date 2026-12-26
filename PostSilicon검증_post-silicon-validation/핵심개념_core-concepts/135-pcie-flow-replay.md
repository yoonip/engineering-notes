# 135. PCIe Flow Control & Replay — credit와 링크 재전송

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PCIe는 수신 buffer 용량과 전송 진행을 제어하는 flow control 및 link 오류에 대응하는 신뢰성 mechanism을 제공한다. 전통적인 non-Flit mode의 credit, ACK/NAK, replay를 중심으로 이해하되 최신 mode와 구분한다.

## 2. 내부 구조와 동작

```text
Available credits → Send packet → Receiver buffer / integrity check → ACK or retry/replay → Credit update
```

- posted, non-posted, completion 등의 header/data credit는 수신 측 buffer 사용과 관련된다. 실제 credit 계산 단위와 update rule은 규격을 확인한다.
- non-Flit mode에서 link-level integrity error는 NAK/replay 등의 mechanism으로 처리될 수 있다. upper-layer completion과 link-level acknowledgment를 구분한다.
- replay buffer, receiver buffer, outstanding tags 및 downstream backpressure가 throughput과 tail latency에 영향을 준다. credit 부족은 정상 flow control 상태일 수 있다.

## 3. 세 가지 이해 사례

1. 수신 credit가 부족하면 transmitter가 대기하는 것은 데이터 손상을 막기 위한 정상 동작일 수 있다.
2. LCRC 오류에 따른 replay가 많아지면 application data mismatch 없이도 throughput이 감소할 수 있다.
3. receiver가 진행하지 않으면 buffer saturation과 request timeout이 연결될 수 있어 최초 stall과 이후 오류를 구분한다.

## 4. 실무에서 보는 증거와 오류 판단

credit class/availability, replay counters, sequence, outstanding requests, link state 및 traffic pattern을 함께 본다.

## 5. 면접에서 설명하기

**질문:** ACK가 왔으면 application이 요청 결과를 처리한 것인가?

**답:** 아니다. link-level ACK는 해당 link 전달에 관련되며 transaction completion 및 application 결과와 다른 계층이다.

## 6. 관련 개념과 참고 자료

[132-pcie-tlp-dllp](132-pcie-tlp-dllp.md) · [133-pcie-completions](133-pcie-completions.md) · [134-pcie-ltssm](134-pcie-ltssm.md) · [127-noc-qos](127-noc-qos.md)

- <https://pcisig.com/specifications>
- <https://pcisig.com/faq>

[전체 개념 목차](README.md)
