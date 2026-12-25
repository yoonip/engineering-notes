# 44. Fault Injection — 결함 주입과 대응 검증

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

정의된 오류 또는 실패 조건을 의도적으로 만들어 detection, reporting, containment 및 recovery가 요구사항대로 동작하는지 확인하는 검증 방법이다. simulation이나 software mock에서의 주입과 실제 물리적 오류는 구분한다.

## 2. 구조와 흐름

```text
Define fault model → Inject at known point → Observe detection → Contain/recover → Verify outcome
```

- fault는 원인 수준의 이상, error는 잘못된 내부 상태, failure는 제공 서비스가 요구를 위반한 결과로 구분할 수 있다. fault model이 무엇을 대표하는지 명시한다.
- 주입 위치는 software return value, protocol response, memory codeword, timeout 등 여러 계층이 가능하다. 지원된 오류 주입 인터페이스와 격리된 시험 환경을 사용한다.
- oracle은 예상 detection, error report, data integrity 및 recovery 결과를 정의한다. error counter만 증가했다고 전체 대응이 성공한 것은 아니다.

## 3. 이해를 돕는 사례

1. 가상의 DMA descriptor 오류를 모델에서 주입하면 invalid request가 거부되는지와 기존 buffer가 손상되지 않는지를 따로 판단한다.
2. 메모리 ECC 단일 오류와 이중 오류의 예상 반응은 서로 다르다. correctable과 uncorrectable을 같은 결과로 판정하지 않는다.
3. software mock이 timeout을 반환하도록 만들면 상위 retry·cleanup을 검증할 수 있지만 실제 bus timeout 감지 회로의 동작을 증명하지는 않는다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 주입 지점, fault class, 기대 반응, 실제 관측 지점, containment 범위 및 복구 후 데이터 검증을 연결한다.
- 예시는 개념 수준이며 실제 하드웨어·운영 시스템에 위험한 오류 주입을 수행하지 않는다.

## 5. 스스로 설명하기

**질문:** 결함 주입 후 시스템이 재부팅되면 성공인가?

**답:** 요구사항에 따라 다르다. 오류 감지·보고·영향 격리·재부팅 후 상태 및 데이터 무결성이 기대와 일치해야 한다.

## 6. 관련 개념과 참고 자료

[39-ecc-ras](39-ecc-ras.md) · [46-silent-data-corruption](46-silent-data-corruption.md) · [48-error-recovery](48-error-recovery.md) · [65-ras](65-ras.md)

- [Linux fault injection](https://docs.kernel.org/fault-injection/index.html)
- [Linux PCI error recovery](https://docs.kernel.org/PCI/pci-error-recovery.html)

[전체 개념 목차](README.md)
