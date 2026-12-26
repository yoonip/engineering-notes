# 137. PCIe AER & DPC — 오류 보고와 영향 격리

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Advanced Error Reporting(AER)은 PCIe 오류의 종류, 상태 및 관련 정보를 보고하는 capability다. Downstream Port Containment(DPC)는 지원 port에서 특정 오류의 영향을 downstream hierarchy에 격리하도록 돕는 mechanism이다.

## 2. 내부 구조와 동작

```text
Link/transaction error → AER status/severity/log → Root reporting → DPC/driver recovery if applicable
```

- correctable error와 uncorrectable non-fatal/fatal error를 구분한다. severity 설정, mask 및 reporting enable에 따라 OS 관측이 달라질 수 있다.
- AER header log, requester ID 및 error status는 관련 transaction을 추적하는 단서다. 최초 오류와 후속 연쇄 오류가 다를 수 있다.
- DPC가 작동하면 downstream 접근이 차단되거나 link 상태가 바뀔 수 있다. platform과 driver의 recovery callback 및 device 재초기화가 별도로 필요하다.

## 3. 세 가지 이해 사례

1. correctable link error가 증가해도 application은 성공할 수 있지만 margin/throughput 문제의 신호일 수 있다.
2. fatal error 이후 MMIO read 실패가 발생하면 MMIO 자체가 최초 원인인지 containment 결과인지 구분한다.
3. AER log가 없더라도 reporting disabled, unsupported path 또는 검출 범위 밖의 오류 가능성이 있다.

## 4. 실무에서 보는 증거와 오류 판단

error status/mask/severity, header log, source BDF, link state, DPC status, first failure timestamp 및 recovery 결과를 확인한다.

## 5. 면접에서 설명하기

**질문:** AER counter가 0이면 PCIe 데이터 무결성이 완벽한가?

**답:** 아니다. AER가 검출·보고하는 범위와 실제 end-to-end 데이터 검증은 별개다.

## 6. 관련 개념과 참고 자료

[13-pcie](13-pcie.md) · [39-ecc-ras](39-ecc-ras.md) · [48-error-recovery](48-error-recovery.md) · [65-ras](65-ras.md)

- <https://docs.kernel.org/PCI/pcieaer-howto.html>
- <https://docs.kernel.org/PCI/pci-error-recovery.html>

[전체 개념 목차](README.md)
