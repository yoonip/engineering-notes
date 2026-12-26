# 139. PCIe ASPM & L1 Substates — 링크 저전력 상태

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Active State Power Management는 PCIe link의 traffic이 없을 때 저전력 상태를 사용할 수 있게 하는 기능이다. L0s, L1 및 지원되는 L1 substates 등의 state와 exit latency, clock/power 조건을 이해한다.

## 2. 내부 구조와 동작

```text
Active L0 → Idle policy / ASPM negotiation → Low-power state → Wake / exit → L0
```

- ASPM capability, advertised exit latency, endpoint/root port 지원 및 OS/firmware policy를 함께 고려한다. 모든 generation과 장치가 모든 상태를 지원하는 것은 아니다.
- L1 substates에서는 구현에 따라 reference clock 및 power-related signaling에 추가 조건이 생길 수 있다. device D-state 및 system sleep과 link state를 구분한다.
- 저전력 상태 진입·복귀는 energy와 latency의 tradeoff를 만든다. idle 직후 first transaction, link recovery 및 intermittent error가 중요한 검증 관점이다.

## 3. 세 가지 이해 사례

1. idle 후 첫 DMA 요청의 latency만 길어지면 ASPM exit latency와 device runtime resume을 분리한다.
2. ASPM 사용 시에만 link 오류가 발생하면 clock/power transition, link readiness 및 firmware policy를 비교한다.
3. 연속 부하로 L0만 유지되는 시험은 L1 진입·이탈 경로를 자극하지 않을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

advertised/enabled ASPM state, link transition trace, device PM state, idle duration, wake latency 및 first I/O를 기록한다.

## 5. 면접에서 설명하기

**질문:** ASPM을 끄면 전력 관련 오류의 근본 원인이 해결되는가?

**답:** 아니다. 조건을 우회해 재현을 줄일 수는 있지만 실제 transition 실패 원인과 전력 요구를 별도로 분석해야 한다.

## 6. 관련 개념과 참고 자료

[18-power-thermal](18-power-thermal.md) · [107-runtime-pm](107-runtime-pm.md) · [134-pcie-ltssm](134-pcie-ltssm.md) · [153-power-states](153-power-states.md)

- <https://pcisig.com/specifications>
- <https://docs.kernel.org/power/runtime_pm.html>

[전체 개념 목차](README.md)
