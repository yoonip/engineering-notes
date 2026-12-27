# 349. Register Specification — CMSIS-SVD·IP-XACT·SystemRDL

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

machine-readable register description은 register address, field, access policy, reset value 및 interface 정보를 구조화해 software header, documentation, test model 및 RTL 관련 tool flow의 일관성을 높이는 데 활용된다. 표준마다 표현 범위가 다르다.

## 2. 내부 구조와 동작

```text
Register specification → Machine-readable metadata → Header/doc/model generation → Implementation comparison
```

- CMSIS-SVD는 processor peripheral의 register information을 표현하는 format이다. IP-XACT는 IP 구성, bus interface, address map 및 register 등을 포함하는 IEEE 1685 계열 metadata 표준이다.
- SystemRDL은 register description을 위한 언어이며 tooling을 통해 여러 representation을 생성할 수 있다. side effect 및 access policy를 실제 지원되는 semantic으로 표현한다.
- generated header가 spec과 일치하더라도 RTL implementation과 physical behavior가 일치하는지 별도 검증해야 한다. source-of-truth version 및 generation process를 관리한다.

## 3. 세 가지 이해 사례

1. 가상의 register offset 변경 후 header만 이전 version이면 software는 다른 register를 접근할 수 있다.
2. W1C field가 일반 RW로 기술되면 자동 생성한 test가 잘못된 expected behavior를 사용할 수 있다.
3. reset value를 비교할 때 firmware initialization이 이미 register를 변경했는지 확인해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

register spec/version, address/field widths, access/side effects, reset semantics, generated artifact hash, RTL/reference consistency 및 actual observable state를 확인한다.

## 5. 면접에서 설명하기

**질문:** SVD 파일이 올바르면 chip register의 실제 동작도 보장되는가?

**답:** 아니다. metadata의 정확성과 implementation의 요구 충족 여부는 별도 검증 대상이다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [108-dt-bindings-overlays](108-dt-bindings-overlays.md) · [169-requirement-traceability](169-requirement-traceability.md) · [219-register-access-patterns](219-register-access-patterns.md)

- <https://arm-software.github.io/CMSIS_6/latest/SVD/index.html>
- <https://accellera.org/downloads/standards/ip-xact>
- <https://www.accellera.org/downloads/standards/systemrdl>

[전체 개념 목차](README.md)
