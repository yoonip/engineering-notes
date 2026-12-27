# 290. Amdahl's & Gustafson's Law — 병렬화와 가속 한계

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 수치와 사례는 설명용이며 실제 실행 또는 실물 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

병렬 처리 및 accelerator의 효과는 전체 작업 중 가속 가능한 부분과 나머지 serial·communication 부분에 의해 제한된다. Amdahl과 Gustafson은 서로 다른 workload 규모 가정 아래 speedup을 설명하는 모델이다.

## 2. 내부 구조와 동작

```text
Total workload → Serial fraction + parallel fraction → Accelerate/scale part → End-to-end elapsed time
```

- 고정 workload의 단순 Amdahl model에서 speedup S=1/((1−p)+p/s)이며 p는 가속 대상 시간 비율, s는 해당 부분의 speedup이다. overhead가 없다는 이상적 가정을 포함한다.
- Gustafson model은 자원 증가에 따라 workload를 확장하는 관점에서 scaled speedup을 설명한다. fixed-size latency 요구와 동일 모델이 아니다.
- 실제 accelerator offload에는 input/output copy, dispatch, synchronization, preprocessing 및 fallback cost가 생길 수 있다.

## 3. 세 가지 이해 사례

1. 전체 시간의 80%가 10배 빨라져도 이상적인 전체 speedup은 1/(0.2+0.08)≈3.57배다.
2. 전체 실행 시간 중 30%가 serial이라면 해당 fixed-size 이상 model의 무한 가속 상한은 약 3.33배다.
3. GPU kernel만 20배 개선됐어도 host-device copy 및 runtime overhead가 크면 end-to-end 이득은 작을 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

baseline phase timing, workload size, accelerated fraction, communication/synchronization overhead, actual completed work 및 power/latency 요구를 명시한다.

## 5. 면접에서 설명하기

**질문:** 가속기 TOPS가 두 배면 전체 application도 무조건 두 배 빨라지는가?

**답:** 아니다. 가속되지 않는 부분과 memory/communication overhead가 전체 speedup을 제한한다.

## 6. 관련 개념과 참고 자료

[58-gpu-npu](58-gpu-npu.md) · [63-performance-profiling](63-performance-profiling.md) · [194-roofline](194-roofline.md) · [240-accelerator-runtime-queues](240-accelerator-runtime-queues.md)

- <https://docs.nvidia.com/cuda/cuda-c-best-practices-guide/>

[전체 개념 목차](README.md)
