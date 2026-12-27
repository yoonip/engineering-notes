# 259. PAM4 & Flit/FEC — 고속 링크의 오류 처리

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

PAM4는 4개의 signal level로 symbol당 2 bit를 표현할 수 있는 modulation 방식이다. 낮아지는 voltage margin과 오류 특성 때문에 protocol은 적절한 coding, FEC 및 retry 등의 reliability mechanism을 사용할 수 있다.

## 2. 내부 구조와 동작

```text
Bits → PAM4 symbols → Channel → Symbol decisions → FEC correction → CRC/retry policy → Payload
```

- 같은 symbol rate에서 NRZ와 PAM4의 이상 bit rate는 각각 1 bit/symbol, 2 bit/symbol이다. PAM4는 여러 level 사이의 eye를 평가하며 noise와 nonlinearity 영향을 받는다.
- PCIe 6.0은 64 GT/s의 PAM4 signaling과 256-byte Flit 구조를 채택하며 FEC/CRC와 retry를 활용한다. 기존 non-Flit 모드의 TLP별 CRC 구조와 동일하지 않다.
- pre-FEC BER, corrected error, uncorrectable block, replay 및 post-protection data integrity는 측정 계층이 다르다. FEC가 모든 오류를 제거한다고 가정하지 않는다.

## 3. 세 가지 이해 사례

1. 32 Gbaud의 PAM4는 이상적으로 64 Gbit/s raw bit rate를 표현한다. user payload rate는 overhead를 제외해야 한다.
2. raw symbol error가 늘어도 FEC로 교정되면 application mismatch가 없을 수 있지만 error margin과 replay를 별도로 관찰한다.
3. 같은 payload throughput에서 FEC correction이 증가하는 조건은 장기 margin 문제의 단서가 될 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

modulation, symbol/bit rate, coding/FEC mode, pre/post-FEC counters, corrected/uncorrected events, retries, eye 및 end-to-end data를 구분한다.

## 5. 면접에서 설명하기

**질문:** PCIe Gen6의 raw BER과 이전 NRZ generation의 BER을 숫자만 비교하면 되는가?

**답:** 아니다. modulation, measurement definition, FEC·CRC·replay 이후의 시스템 오류 요구까지 구분해야 한다.

## 6. 관련 개념과 참고 자료

[140-pcie-bandwidth](140-pcie-bandwidth.md) · [142-prbs](142-prbs.md) · [143-ber-confidence](143-ber-confidence.md) · [144-eye-bathtub](144-eye-bathtub.md)

- <https://pcisig.com/what-flit-mode-and-why-did-pci-sig-move-unit-data-exchange>
- <https://pcisig.com/pci-express-6.0-specification>

[전체 개념 목차](README.md)
