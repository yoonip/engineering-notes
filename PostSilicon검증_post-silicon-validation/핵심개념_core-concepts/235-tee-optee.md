# 235. TEE & OP-TEE — 격리된 보안 실행 환경

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

TEE(Trusted Execution Environment)는 지원 architecture와 platform security mechanism을 활용해 일반 실행 환경과 격리된 trusted application 및 서비스 환경을 제공하는 개념이다. OP-TEE는 대표적인 open-source TEE 구현이다.

## 2. 내부 구조와 동작

```text
Normal-world client → TEE driver / call interface → Secure monitor → Trusted OS / TA → Protected resource
```

- normal world와 secure world의 접근 경계는 CPU security state, memory/controller attribution, interrupt 및 platform protection에 의존한다. software process separation과 동일하지 않다.
- trusted application(TA)과 normal-world client는 명시된 request/response 및 shared memory 규약을 통해 상호작용할 수 있다. input validation과 shared data의 trust boundary를 고려한다.
- OP-TEE, TF-A 및 bootloader는 서로 다른 역할을 갖는다. trusted OS image의 authentication, resource configuration 및 firmware handoff가 필요하다.

## 3. 세 가지 이해 사례

1. normal-world client가 shared memory를 통해 request를 전달할 때 길이·pointer·lifetime이 정확해야 한다.
2. 지원하지 않는 trusted service 요청은 정의된 return code를 반환해야 하며 모든 실패를 hardware fault로 간주하지 않는다.
3. secure-only region 접근이 거부되더라도 정상적인 isolation policy의 결과일 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

security state/EL, SMC interface, shared memory region, TA UUID/version, request length, return codes, authorization 및 memory access policy를 확인한다.

## 5. 면접에서 설명하기

**질문:** TrustZone이 있으면 OP-TEE가 반드시 설치되어 있는가?

**답:** 아니다. TrustZone은 architecture mechanism이며 OP-TEE는 선택 가능한 TEE software 구현 중 하나다.

## 6. 관련 개념과 참고 자료

[30-trustzone-tfa](30-trustzone-tfa.md) · [92-psci-smccc](92-psci-smccc.md) · [216-arm-privilege-registers](216-arm-privilege-registers.md) · [236-io-isolation](236-io-isolation.md)

- <https://optee.readthedocs.io/>
- <https://trustedfirmware-a.readthedocs.io/>

[전체 개념 목차](README.md)
