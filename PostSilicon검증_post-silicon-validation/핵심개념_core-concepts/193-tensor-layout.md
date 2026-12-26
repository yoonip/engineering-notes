# 193. Tensor Layout & Tiling — shape·stride·padding·데이터 배열

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

tensor는 다차원 배열의 논리적 representation이다. shape, dtype, stride, memory layout 및 tiling은 논리 index가 물리 buffer의 어느 offset을 가리키는지와 accelerator가 데이터를 어떻게 읽는지를 결정한다.

## 2. 내부 구조와 동작

```text
Logical indices + shape/stride → Linear offset → DMA/tiles → Compute → Reconstruct output layout
```

- row-major/column-major 및 NCHW/NHWC 등은 axis의 memory ordering을 설명한다. reshape, transpose, contiguous copy 및 view는 서로 다른 동작이다.
- element offset은 일반적인 strided representation에서 base+Σ(index_i×stride_i)로 표현할 수 있다. stride 단위(byte/element), padding 및 alignment를 명시한다.
- tiling은 큰 tensor를 local buffer/compute array가 처리할 수 있는 부분으로 나눈다. 마지막 partial tile과 zero-padding, boundary mask 및 output reconstruction이 중요하다.

## 3. 세 가지 이해 사례

1. row-major 2×3 배열에서 index [1,2]의 element offset은 1×3+2=5다. 4-byte element면 byte offset 20이다.
2. NCHW buffer를 NHWC로 잘못 해석하면 bytes가 전혀 손상되지 않아도 channel/coordinate 값이 잘못된다.
3. tile 크기 16에 dimension 18이라면 마지막 2개 유효 element와 padding/invalid lane의 처리 규칙을 확인한다.

## 4. 실무에서 보는 증거와 오류 판단

shape, dtype, layout/stride units, buffer length, padding/alignment, DMA descriptors, tile coverage, output coordinate 및 first mismatch를 연결한다.

## 5. 면접에서 설명하기

**질문:** Tensor shape만 알면 메모리 주소를 항상 계산할 수 있는가?

**답:** 아니다. layout, stride, element size 및 base offset을 알아야 한다.

## 6. 관련 개념과 참고 자료

[10-dma](10-dma.md) · [58-gpu-npu](58-gpu-npu.md) · [189-gpu-execution-memory](189-gpu-execution-memory.md) · [190-npu-systolic](190-npu-systolic.md)

- <https://onnx.ai/onnx/intro/concepts.html>
- <https://docs.nvidia.com/cuda/cuda-c-programming-guide/>

[전체 개념 목차](README.md)
