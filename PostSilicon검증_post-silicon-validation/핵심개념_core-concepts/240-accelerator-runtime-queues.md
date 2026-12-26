# 240. Accelerator Firmware & Runtime — 명령 큐·doorbell·fence

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례와 수치는 설명용이며 실물 측정이나 실행 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

AI/GPU/NPU accelerator는 host runtime과 driver가 command 및 buffer를 준비하고 firmware 또는 hardware scheduler가 실행을 관리하는 구조를 사용할 수 있다. command format, queue ownership, synchronization 및 completion의 계약이 중요하다.

## 2. 내부 구조와 동작

```text
Host application → Runtime/driver → Command queue + DMA mappings → Doorbell → Firmware/scheduler → Compute → Completion/fence
```

- command queue는 operator/kernel, buffer addresses, shapes, execution dependency 등의 정보를 표현할 수 있다. 실제 descriptor와 firmware ABI는 제품별로 다르다.
- fence/event는 특정 작업의 완료 또는 dependency를 알리는 synchronization object다. submission success, execution completion 및 data visibility를 구분한다.
- context isolation, queue priority, preemption, timeout/recovery, firmware version 및 device memory lifetime이 동시 workload의 정확성과 성능에 영향을 준다.

## 3. 세 가지 이해 사례

1. host가 command의 buffer mapping을 completion 이전에 해제하면 accelerator가 늦게 해당 주소를 접근할 수 있다.
2. operator B가 A의 output을 필요로 하는데 dependency가 누락되면 B가 미완성 값을 읽을 수 있다.
3. command completion은 성공인데 tensor 결과만 다르면 data layout, precision, DMA ordering 및 compute path를 분리한다.

## 4. 실무에서 보는 증거와 오류 판단

runtime/driver/firmware revisions, command/queue ID, buffer ownership, mapping, dependency/fence, completion status, first tensor mismatch 및 reset scope를 기록한다. 특정 비공개 chip 구현을 사실로 추정하지 않는다.

## 5. 면접에서 설명하기

**질문:** accelerator command 제출 API가 성공하면 inference 결과도 준비된 것인가?

**답:** 아니다. API의 submission 의미와 device completion·data visibility의 계약을 별도로 확인해야 한다.

## 6. 관련 개념과 참고 자료

[58-gpu-npu](58-gpu-npu.md) · [109-dma-descriptor-ring](109-dma-descriptor-ring.md) · [195-accelerator-reference](195-accelerator-reference.md) · [193-tensor-layout](193-tensor-layout.md)

- <https://docs.kernel.org/gpu/drm-mm.html>
- <https://docs.nvidia.com/cuda/cuda-c-programming-guide/>

[전체 개념 목차](README.md)
