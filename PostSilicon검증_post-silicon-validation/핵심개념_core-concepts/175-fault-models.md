# 175. Fault Models — stuck-at·transient·intermittent·systematic

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

fault model은 실제 가능한 고장 mechanism을 검증 가능한 추상적 오류 조건으로 표현한다. fault model의 범위가 검출 coverage와 결과 해석을 결정한다.

## 2. 내부 구조와 동작

```text
Physical/design/software failure hypothesis → Abstract fault model → Stimulus or injection → Detection/response
```

- stuck-at fault는 signal이 특정 논리 값에 고정된 모델이고 transition fault는 transition timing 관련 오류를 나타내는 제조 시험 모델이다. 실제 모든 physical defect를 포함하지 않는다.
- transient fault는 일시적으로 발생할 수 있고 intermittent fault는 특정 조건이나 간헐적 상태에서 반복될 수 있다. permanent fault와 재현 방식이 다르다.
- systematic design/software defect는 특정 입력·상태 조합에서 반복적으로 발생할 수 있다. random hardware fault와 구분하며 fault injection model이 실제 mechanism을 얼마나 대표하는지 평가한다.

## 3. 세 가지 이해 사례

1. 메모리의 단일 bit flip 모델은 ECC detection/correction 검증에 유용하지만 모든 DRAM timing 오류를 대표하지 않는다.
2. DMA completion drop을 software mock으로 만들면 timeout 처리 검증은 가능하나 실제 interrupt controller failure 검출은 별개다.
3. 특정 temperature에서만 실패하는 현상은 온도 관련 margin 가설을 세우되 fixture·software timing 변화도 검토한다.

## 4. 실무에서 보는 증거와 오류 판단

fault class, injection location, duration, affected state, realistic assumption, detection coverage 및 expected recovery를 문서화한다.

## 5. 면접에서 설명하기

**질문:** fault injection에서 100% 검출했으면 실제 모든 fault를 검출하는가?

**답:** 아니다. 주입한 fault model과 조건에 대한 coverage이며 모델 밖의 실제 결함은 별도다.

## 6. 관련 개념과 참고 자료

[39-ecc-ras](39-ecc-ras.md) · [44-fault-injection](44-fault-injection.md) · [49-dft](49-dft.md) · [170-coverage](170-coverage.md)

- <https://docs.kernel.org/fault-injection/index.html>
- <https://www.jedec.org/standards-documents>

[전체 개념 목차](README.md)
