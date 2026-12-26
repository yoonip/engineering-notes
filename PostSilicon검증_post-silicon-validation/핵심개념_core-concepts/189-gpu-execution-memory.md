# 189. GPU Execution & Memory — 병렬 실행과 메모리 계층

> 독립 개념 학습 · Post-Silicon Validation 심화. 모든 사례는 설명용이며 실제 측정 결과가 아닙니다.

## 1. 무엇이고 왜 필요한가

GPU는 많은 실행 주체를 병렬 처리하여 높은 throughput을 목표로 하는 processor다. thread grouping, scheduling, register/local/shared/global memory 및 cache 구조가 performance와 correctness를 결정하며 vendor마다 용어와 구현이 다르다.

## 2. 내부 구조와 동작

```text
Host submits kernel → Thread blocks/workgroups → Execution lanes → Registers/shared memory/cache → Device DRAM
```

- CUDA의 warp/block/grid, 다른 architecture의 wavefront/workgroup 등은 실행 grouping을 설명한다. SIMD/SIMT의 구현 차이와 branch divergence의 영향을 구분한다.
- memory coalescing은 여러 lane의 접근을 효율적인 memory transaction으로 결합하는 데 관련된다. alignment, stride 및 cache policy가 성능에 영향을 준다.
- occupancy는 지원 자원에 대한 active execution group 비율의 한 지표다. register pressure와 shared memory allocation 등이 영향을 주며 높은 occupancy가 높은 성능을 보장하지 않는다.

## 3. 세 가지 이해 사례

1. 연속 lane이 연속 주소를 읽는 pattern과 큰 stride로 흩어진 pattern은 memory transaction 효율이 달라질 수 있다.
2. 한 execution group의 일부 lane만 다른 branch를 수행하면 유효 parallelism이 감소할 수 있다.
3. register를 많이 사용하는 kernel은 spill이나 active group 수 감소로 성능이 바뀔 수 있다.

## 4. 실무에서 보는 증거와 오류 판단

kernel launch configuration, data layout, occupancy, active lanes, memory traffic, synchronization, numerical result 및 latency를 구분한다.

## 5. 면접에서 설명하기

**질문:** GPU의 core 수가 두 배면 모든 kernel 성능이 두 배인가?

**답:** 아니다. workload parallelism, memory bandwidth, divergence, resource occupancy 및 launch overhead 등이 제한할 수 있다.

## 6. 관련 개념과 참고 자료

[58-gpu-npu](58-gpu-npu.md) · [81-cache-mapping](81-cache-mapping.md) · [193-tensor-layout](193-tensor-layout.md) · [194-roofline](194-roofline.md)

- <https://docs.nvidia.com/cuda/cuda-c-programming-guide/>
- <https://rocm.docs.amd.com/>

[전체 개념 목차](README.md)
