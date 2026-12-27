# 403. Linux DMAengine — DMA API와 engine client의 역할 차이

> 독립 개념 학습 · Post-Silicon Validation 심화. 수치와 상황은 원리 설명용이며 실제 실행·실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

Linux DMAengine framework는 지원 DMA controller의 channel과 transfer descriptor 등을 client driver가 사용할 수 있도록 한다. DMA mapping API는 CPU buffer를 device가 접근할 수 있는 주소와 mapping lifecycle로 연결하는 별도 interface다.

## 2. 내부 구조와 동작

```text
Client requests channel → Configure/prepare descriptor → Submit → Issue pending → Completion callback → Terminate/release as appropriate
```

- DMAengine client는 지원 transfer type과 channel capability에 맞게 request/configuration/preparation/submission을 수행한다. submit 성공과 actual execution 시작·완료를 구분한다.
- DMAengine provider는 hardware channel과 descriptor/IRQ/resource를 framework에 연결한다. 모든 device의 자체 DMA controller가 동일 client framework를 사용하는 것은 아니다.
- mapping direction, DMA address, descriptor lifetime, callback context, termination/synchronization 및 residue의 지원 의미를 확인한다.

## 3. 세 가지 이해 사례

1. descriptor를 submit했어도 pending request를 issue하지 않으면 구현 계약에 따라 실행이 시작되지 않을 수 있다.
2. DMA callback 발생과 실제 payload의 expected bytes 일치는 별도의 oracle가 필요하다.
3. channel termination을 요청한 뒤 callback과 DMA가 완전히 종료되었는지 확인해야 buffer를 안전하게 해제할 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

DMA channel/provider identity, capabilities, mapping, descriptor/cookie, submit/issue time, completion/residue, callback context, termination 및 data integrity를 기록한다.

## 5. 면접에서 설명하기

**질문:** dma_map_single은 DMA 전송을 실제로 시작하는 함수인가?

**답:** 아니다. device address mapping을 제공하며 전송 제출·실행은 별도 controller/driver API의 역할이다.

## 6. 관련 개념과 참고 자료

[06-linux-device-driver](06-linux-device-driver.md) · [10-dma](10-dma.md) · [110-linux-dma-api](110-linux-dma-api.md) · [396-dma-request-mux](396-dma-request-mux.md)

- <https://docs.kernel.org/driver-api/dmaengine/client.html>
- <https://docs.kernel.org/driver-api/dmaengine/provider.html>

[전체 개념 목차](README.md)
