# 372. AXI AxCACHE·AxPROT·AxQOS — transaction 속성

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AXI의 address channel에는 주소와 length뿐 아니라 cacheability/bufferability 및 protection, QoS 등 transaction 특성을 표현하는 control signal이 있다. 실제 fabric과 target이 이러한 속성을 어떻게 사용하는지 규격과 SoC 구현을 함께 확인한다.

## 2. 내부 구조와 동작

```text
Master attributes + address → Interconnect policy / conversion → Target access → Response
```

- AxCACHE는 해당 AXI version에서 transaction의 memory attribute 관련 정보를 표현한다. CPU의 page-table memory attribute와 bus signal의 mapping은 architecture 및 master 구현에 따른다.
- AxPROT는 privileged/security/instruction-data 관련 구분을 표현할 수 있다. signal이 존재한다는 사실만으로 접근 보호가 실제 적용된다고 단정하지 않는다.
- AxQOS는 QoS 관련 표시로 arbitration 정책에 활용될 수 있다. QoS 값이 절대 latency나 bandwidth를 보장하는 것은 아니다.

## 3. 세 가지 이해 사례

1. 같은 address의 두 transfer라도 cache-related attribute가 다르면 fabric에서 허용되는 처리 방식이 달라질 수 있다.
2. 보호된 peripheral 접근의 error response를 분석할 때 주소뿐 아니라 security/privilege context를 확인한다.
3. QoS를 변경해도 shared DDR controller가 다른 bottleneck이면 기대한 throughput 증가가 없을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

AxCACHE/AxPROT/AxQOS, memory mapping, master identity, target policy, route, response 및 measured behavior를 비교한다.

## 5. 면접에서 설명하기

**질문:** AxPROT를 설정하면 모든 I/O master의 isolation이 자동으로 보장되는가?

**답:** 아니다. interconnect/firewall 및 target의 실제 enforcement가 필요하다.

## 6. 관련 개념과 참고 자료

[79-memory-attributes](79-memory-attributes.md) · [126-ace-acp](126-ace-acp.md) · [127-noc-qos](127-noc-qos.md) · [236-io-isolation](236-io-isolation.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
