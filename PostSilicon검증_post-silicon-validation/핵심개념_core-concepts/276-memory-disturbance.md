# 276. DRAM Disturbance & Rowhammer Defense — 인접 셀 영향과 보호

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

DRAM의 일부 physical organization에서는 특정 memory activity가 인접 셀의 retention에 영향을 줄 수 있는 disturbance mechanism이 존재한다. Rowhammer는 이러한 위험과 관련된 알려진 현상으로, reliability 및 security 관점의 방어와 검증이 중요하다.

## 2. 내부 구조와 동작

```text
Memory activity → Potential disturbance / retention impact → ECC/refresh-related mitigations → Error detection and containment
```

- cell coupling, manufacturing variation, temperature 및 memory controller의 정책이 disturbance susceptibility에 영향을 줄 수 있다. 일반적인 software stress 실패를 곧바로 disturbance로 단정하지 않는다.
- 지원되는 memory protection 및 refresh-related mitigation은 device/generation에 따라 다르며 ECC가 모든 disturbance error를 방지하는 것은 아니다.
- validation은 공급자 규격과 승인된 memory qualification 환경에서 mitigation의 적용 범위와 오류 보고를 검토해야 한다. 공격성 memory-access 패턴, 취약점 재현 절차 또는 보호 우회는 여기서 다루지 않는다.

## 3. 세 가지 이해 사례

1. 동일 address range에서 CE가 반복될 때 temperature, retention, access activity, device identity 등의 근거로 가설을 분리한다.
2. memory mitigation capability가 문서상 존재해도 실제 firmware configuration 및 지원 상태가 일치하는지 확인해야 한다.
3. 평상시 application PASS는 모든 physical disturbance condition이 안전하다는 의미가 아니다.

## 4. 실무에서 보는 증거와 오류 판단

memory part/revision, firmware mitigation policy, error reporting, environmental conditions, approved test coverage 및 vendor guidance를 확인한다.

## 5. 면접에서 설명하기

**질문:** ECC를 켜면 DRAM disturbance 위험이 완전히 사라지는가?

**답:** 아니다. 오류 분포와 ECC 보호 범위 및 device-specific mitigation에 따라 남는 위험이 있을 수 있다.

## 6. 관련 개념과 참고 자료

[273-dram-refresh-retention](273-dram-refresh-retention.md) · [274-ddr5-ondie-ecc](274-ddr5-ondie-ecc.md) · [238-ecc-scrubbing](238-ecc-scrubbing.md) · [232-functional-safety](232-functional-safety.md)

- <https://www.jedec.org/standards-documents>
- <https://docs.kernel.org/admin-guide/RAS/main.html>

[전체 개념 목차](README.md)
