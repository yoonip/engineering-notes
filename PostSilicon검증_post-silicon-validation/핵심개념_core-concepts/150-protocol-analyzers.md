# 150. Logic Analyzer & Protocol Analyzer — 논리와 패킷 관측

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

logic analyzer는 여러 digital signal을 threshold와 sampling 기준으로 관측하는 도구다. protocol analyzer는 특정 protocol의 frame, transaction 및 state를 해석한다. scope, FPGA ILA와 각각 관측 경계가 다르다.

## 2. 내부 구조와 동작

```text
Signal pins / interposer / FPGA probes → Sampling/capture → Protocol decoder → Correlated transaction timeline
```

- timing acquisition과 state acquisition은 독립 sample clock 또는 DUT clock과의 관계에서 차이가 있다. threshold 설정은 analog voltage margin 측정과 다르다.
- protocol decode는 capture된 bit를 protocol field와 event로 해석한다. decoder 설정 오류, capture loss, unsupported mode가 결과를 왜곡할 수 있다.
- interposer나 probe가 신호에 영향을 줄 수 있다. ILA는 내부 FPGA signal의 제한된 capture를 제공하며 외부 physical channel 전체를 직접 보지 않는다.

## 3. 세 가지 이해 사례

1. SPI decoder가 잘못된 CPOL/CPHA를 가정하면 정상 wire signal도 잘못된 byte로 표시할 수 있다.
2. PCIe analyzer에 요청과 completion이 보이면 tag와 status를 추적할 수 있지만 CPU cache의 stale line 자체를 자동 관측하지 않는다.
3. ILA와 external analyzer의 timestamp가 다르면 공통 event 또는 timebase alignment가 필요하다.

## 4. 실무에서 보는 증거와 오류 판단

관측 지점, threshold/sample mode, decoder configuration, capture loss, trigger 및 time synchronization을 기록한다.

## 5. 면접에서 설명하기

**질문:** 프로토콜 analyzer에서 오류가 없으면 signal integrity도 정상인가?

**답:** 아니다. protocol decoder가 관측한 범위와 전기적 margin은 다른 증거다.

## 6. 관련 개념과 참고 자료

[43-debug-jtag](43-debug-jtag.md) · [132-pcie-tlp-dllp](132-pcie-tlp-dllp.md) · [149-oscilloscope-probing](149-oscilloscope-probing.md) · [176-evidence-logging](176-evidence-logging.md)

- <https://www.tek.com/en/logic-analyzers>
- <https://www.keysight.com/>

[전체 개념 목차](README.md)
