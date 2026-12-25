# 58. GPU & NPU — 병렬 계산 가속기

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

GPU와 NPU는 다수의 연산 및 높은 데이터 처리량이 필요한 workload를 가속하는 프로세서 계열이다. GPU는 일반적으로 대규모 병렬 실행에, NPU는 neural network 연산·dataflow에 최적화되는 경우가 많지만 실제 architecture는 제품별로 다르다.

## 2. 구조와 흐름

```text
Host runtime → Command queue → Compute engines / MAC array → Local SRAM/cache → External memory → Result
```

- GPU의 SIMT/SIMD 계열 실행과 thread grouping은 architecture마다 다르다. NPU는 tensor operation, systolic array, vector unit 등의 구조를 활용할 수 있다.
- MAC(multiply-accumulate), matrix/tensor 연산, data reuse, tiling 및 memory bandwidth가 성능에 영향을 준다. peak TOPS/FLOPS는 실제 workload의 sustained throughput과 다르다.
- FP32/FP16/BF16/INT8 등 precision, accumulation width, rounding, saturation 및 quantization은 결과 정확성과 연산 비용에 영향을 준다. operator별 reference와 tolerance가 필요하다.

## 3. 이해를 돕는 사례

1. 1024개의 MAC unit이 각 cycle에 1 MAC을 처리하고 1 GHz로 동작한다고 가정하면 peak는 1.024 TMAC/s다. multiply와 add를 각각 1 operation으로 세는 convention에서는 2.048 TOPS에 해당한다.
2. 연산기가 충분히 빨라도 external memory bandwidth가 부족하면 data supply가 bottleneck이 된다.
3. 낮은 precision의 결과가 FP32 reference와 다른 경우 허용된 rounding/quantization 차이와 실제 계산 결함을 구분해야 한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- operator coverage, tensor shape/layout, precision, independent reference, numerical tolerance, throughput, memory traffic, power 및 error reporting을 구분한다.
- 특정 Tesla AI chip 내부 architecture의 비공개 구현이나 실물 측정치를 추정하여 사실로 기록하지 않는다.

## 5. 스스로 설명하기

**질문:** TOPS가 높으면 모든 AI 모델의 inference가 더 빠른가?

**답:** 아니다. operator 지원, utilization, memory bandwidth, batch size, precision, software 및 latency 요구에 따라 실제 성능이 달라진다.

## 6. 관련 개념과 참고 자료

[08-cache-coherency](08-cache-coherency.md) · [10-dma](10-dma.md) · [18-power-thermal](18-power-thermal.md) · [63-performance-profiling](63-performance-profiling.md)

- [NVIDIA CUDA programming guide](https://docs.nvidia.com/cuda/cuda-c-programming-guide/)
- [ONNX operator specifications](https://onnx.ai/onnx/operators/)
- [MLPerf benchmarks](https://mlcommons.org/benchmarks/)

[전체 개념 목차](README.md)
