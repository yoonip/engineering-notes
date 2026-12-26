# 190. NPU & Systolic Array — MAC 배열과 데이터 재사용

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

NPU는 neural-network workload의 tensor operation을 효율적으로 실행하도록 최적화된 accelerator 계열이다. systolic array는 processing element(PE) 사이를 규칙적으로 이동하는 data와 partial sum을 이용해 matrix 연산 등을 수행하는 대표적 구조다.

## 2. 내부 구조와 동작

```text
Tiled tensors → Input/weight buffers → PE/MAC array → Accumulator → Output buffer → Writeback
```

- matrix multiply C[M,N]=A[M,K]×B[K,N]은 M·N·K개의 MAC을 필요로 하는 단순 dense 연산 모델이다. 실제 architecture는 vector unit, sparse compute, activation 등을 함께 구현할 수 있다.
- weight-stationary, output-stationary, input-stationary 등 dataflow는 PE/local memory에 어떤 데이터를 오래 유지하는지 설명한다. SRAM reuse와 external memory traffic이 중요하다.
- array fill/drain, tile boundary, padding, unsupported shape, data layout 및 accumulator width 때문에 peak MAC rate와 sustained performance가 다르다.

## 3. 세 가지 이해 사례

1. 16×16 PE가 cycle당 1 MAC씩 수행한다고 가정하면 최대 256 MAC/cycle이다. 작은 matrix 또는 tile 경계에서 일부 PE는 idle일 수 있다.
2. A가 2×3, B가 3×4라면 C는 2×4이고 총 24 MAC이다. 실제 multiply/add operation count는 convention에 따라 48 ops로 셀 수 있다.
3. weight buffer를 재사용하면 외부 메모리 읽기량이 줄 수 있지만 output partial sum의 저장 용량도 고려해야 한다.

## 4. 실무에서 보는 증거와 오류 판단

tensor shape/layout, PE utilization, tile schedule, input/weight/partial-sum width, accumulation, DMA ownership, result reference 및 throughput을 확인한다.

## 5. 면접에서 설명하기

**질문:** NPU와 systolic array는 동일한 의미인가?

**답:** 아니다. systolic array는 NPU 등에 활용되는 계산 구조 중 하나이며 모든 NPU가 동일 구조를 사용하는 것은 아니다.

## 6. 관련 개념과 참고 자료

[58-gpu-npu](58-gpu-npu.md) · [117-lpddr-hbm](117-lpddr-hbm.md) · [191-quantization](191-quantization.md) · [194-roofline](194-roofline.md)

- <https://onnx.ai/onnx/operators/>
- <https://mlcommons.org/benchmarks/>

[전체 개념 목차](README.md)
