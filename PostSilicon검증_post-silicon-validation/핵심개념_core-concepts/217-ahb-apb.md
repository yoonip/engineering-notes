# 217. AMBA AHB & APB — 주변장치 버스 계층

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 code 표현은 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AMBA는 on-chip interconnect protocol 계열이다. AHB와 APB는 AXI와 다른 transaction 구조 및 목표를 가지며 bridge를 통해 연결될 수 있다. APB는 일반적으로 단순 peripheral register access에 활용된다.

## 2. 내부 구조와 동작

```text
CPU/master → AXI/AHB interconnect → Bridge → APB peripheral → Response
```

- AHB 계열은 pipelined address/data phase 등을 사용하는 shared/interconnect bus protocol이다. AHB-Lite의 master/response 등 조건은 해당 규격을 따른다.
- APB는 setup/access phase와 PSEL, PENABLE, PREADY 등의 신호로 간단한 peripheral transfer를 표현한다. 지원 version별 error/strobe/protection 신호를 확인한다.
- bridge는 upstream/downstream protocol, data width, clock domain, wait state 및 error response를 변환한다. upstream request 완료와 downstream register side effect의 관계를 이해해야 한다.

## 3. 세 가지 이해 사례

1. APB setup phase에서 PSEL이 활성화되고 이후 access phase에서 PENABLE이 활성화되는 기본 흐름을 이해한다. PREADY가 낮으면 access가 연장될 수 있다.
2. AHB/AXI master에서 보이는 wait가 APB slow peripheral의 정상 응답 시간일 수 있다.
3. bridge의 address mapping 오류는 peripheral register 자체가 정상이어도 잘못된 주소 접근을 만들 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

bus type/version, address map, phase/handshake, wait states, error response, width conversion 및 clock/reset domain을 비교한다.

## 5. 면접에서 설명하기

**질문:** APB와 AXI4-Lite는 완전히 동일한 register bus인가?

**답:** 아니다. 둘 다 제어 register 접근에 쓰일 수 있지만 channel/phase 및 handshake 구조가 다르다.

## 6. 관련 개념과 참고 자료

[04-register-mmio](04-register-mmio.md) · [14-axi-amba](14-axi-amba.md) · [123-axi-lite](123-axi-lite.md) · [125-axi-responses](125-axi-responses.md)

- <https://www.arm.com/architecture/system-architectures/amba/amba-specifications>

[전체 개념 목차](README.md)
