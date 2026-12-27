# 275. Memory Sparing & Chipkill·PPR — 장치 수준 오류와 복구

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

고신뢰 memory subsystem에서는 단일 bit correction 외에 특정 device/segment failure 대응, spare resource로의 전환 또는 DRAM row repair 등 다양한 기능을 제공할 수 있다. 각 방식의 보장 범위와 제품별 구현을 구분한다.

## 2. 내부 구조와 동작

```text
Memory error detected → Locate/diagnose → Correct if supported → Spare/repair or isolate affected region → Verify
```

- Chipkill은 vendor와 platform에서 사용하는 device-level memory error protection 개념/명칭이다. 하나의 DRAM device 고장에 대한 정정 가능 여부는 codeword interleave와 조직에 따라 달라진다.
- rank sparing, row sparing 및 PPR(Post Package Repair)은 서로 다른 granularity와 maintenance mechanism을 의미한다. PPR은 지원 DRAM의 failing row를 spare row로 대체하는 데 관련된다.
- permanent repair, temporary repair 및 data migration/availability 요구는 제품별이다. repair 이후 재시험과 남은 redundancy/health 정보를 관리해야 한다.

## 3. 세 가지 이해 사례

1. 단일 x4 memory device의 여러 bit 오류를 특정 system ECC scheme이 처리할 수 있지만 모든 device 조직에서 같은 능력을 갖는 것은 아니다.
2. 같은 row에서 CE가 반복되는 경우 지원 PPR 또는 page isolation을 고려할 수 있으나 원인 및 정책을 먼저 확인한다.
3. spare resource 사용 뒤 기능이 복구되어도 redundancy 소진과 향후 failure risk는 남을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

device organization, ECC scheme, error location validity, CE/UE history, supported repair granularity, authorization, repair outcome 및 residual redundancy를 확인한다. 실제 repair를 실행하지 않는다.

## 5. 면접에서 설명하기

**질문:** SECDED와 Chipkill은 같은 수준의 보호인가?

**답:** 아니다. SECDED는 codeword의 특정 bit 오류 보장이고 device-level protection은 code/interleave와 장치 조직을 함께 고려한다.

## 6. 관련 개념과 참고 자료

[119-secded](119-secded.md) · [238-ecc-scrubbing](238-ecc-scrubbing.md) · [274-ddr5-ondie-ecc](274-ddr5-ondie-ecc.md) · [65-ras](65-ras.md)

- <https://docs.kernel.org/edac/memory_repair.html>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
