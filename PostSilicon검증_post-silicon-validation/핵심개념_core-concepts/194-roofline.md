# 194. Roofline Model — 계산 한계와 메모리 병목

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

roofline model은 workload의 arithmetic intensity와 system의 compute throughput 및 memory bandwidth 상한을 이용해 가능한 성능 영역을 분석하는 모델이다. theoretical roof와 실측 결과를 구분한다.

## 2. 내부 구조와 동작

```text
Arithmetic intensity (ops/byte) × Memory bandwidth → Memory roof | Peak compute → Compute roof → min of roofs
```

- 단순 roofline에서 attainable performance≤min(peak compute, bandwidth×intensity)로 표현한다. intensity의 byte는 분석하는 memory hierarchy level에 맞게 정의한다.
- compute-bound와 memory-bound의 경계 intensity는 peak compute/bandwidth다. 실제 실행에는 cache, parallelism, instruction mix, synchronization 및 pipeline overhead가 추가된다.
- operation count는 FMA/MAC을 1 또는 2 ops로 세는 convention과 precision에 따라 달라진다. measured sustained bandwidth와 marketing peak를 섞지 않는다.

## 3. 세 가지 이해 사례

1. 가상 peak=10 TOPS, bandwidth=100 GB/s이면 ridge point는 100 ops/byte다. intensity=20이면 memory roof는 2 TOPS다.
2. tiling으로 external memory traffic을 절반으로 줄이면 같은 ops에서 intensity는 두 배가 될 수 있다.
3. 높은 intensity인데 실측 성능이 낮다면 utilization, branch, instruction mix 및 scheduling의 다른 bottleneck을 검토한다.

## 4. 실무에서 보는 증거와 오류 판단

operation/byte 정의, memory level, peak/sustained values, precision, measured workload 및 utilization을 기록한다.

## 5. 면접에서 설명하기

**질문:** Roofline이 예측한 상한이 실제 성능 보장인가?

**답:** 아니다. 이상적 상한 분석이며 구현·workload의 다른 제한으로 더 낮을 수 있다.

## 6. 관련 개념과 참고 자료

[58-gpu-npu](58-gpu-npu.md) · [63-performance-profiling](63-performance-profiling.md) · [117-lpddr-hbm](117-lpddr-hbm.md) · [190-npu-systolic](190-npu-systolic.md)

- <https://crd.lbl.gov/departments/computer-science/PAR/research/roofline/>
- <https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/>

[전체 개념 목차](README.md)
