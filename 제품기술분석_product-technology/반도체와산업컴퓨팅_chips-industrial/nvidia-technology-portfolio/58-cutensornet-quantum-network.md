# 58. NVIDIA cuTensorNet — 텐서 네트워크, 축약 순서, MPS와 양자 시뮬레이션

기준일 2026-12-29. [목차](README.md). 공개 cuQuantum SDK 26.12 및 cuTensorNet 자료 기반 독립 numerical review. GPU, QPU, cuQuantum 실제 실행은 NOT_RUN. 작은 행렬 chain의 contraction order 및 이상적 Bell state marginal만 CPU에서 확인했다. 06번 CUDA-Q와 50번 cuTENSOR의 후속으로 network-level optimization에 집중한다.

## 1. State vector와 tensor network

n-qubit pure state의 dense state vector는 복소수 2^n개가 필요하다. Complex128 가정 시 n=30이면 16 GiB, n=40이면 16 TiB이다. Tensor network는 상태나 연산을 연결된 작은 tensors로 표현하며, entanglement structure와 contraction order에 따라 memory/compute 절약이 가능하다. 모든 quantum circuit가 효율적으로 표현되는 것은 아니다.

| representation | 장점 | 한계 |
|---|---|---|
| dense state vector | direct amplitude access | exponential capacity |
| density matrix | mixed-state description | dense 4^n scaling |
| tensor network | structured contractions | path/memory optimization |
| MPS | one-dimensional tensor chain | bond dimension and entanglement |
| sliced contraction | bounded workspace | extra work and reduction |

cuTensorNet은 cuQuantum SDK 구성 요소로 tensor network 생성, contraction path optimization, slicing, execution plan 및 quantum circuit state 관련 operations를 제공한다 [1].

## 2. Network contraction의 비용

예를 들어 matrix chain A(2×50), B(50×3), C(3×100).
수학적으로 (AB)C=A(BC). Dense matrix multiplication의 MAC count로 계산하면:
| path | 첫 단계 MAC | 다음 MAC | 합 |
|---|---:|---:|---:|
| (AB)C | 2×50×3=300 | 2×3×100=600 | 900 |
| A(BC) | 50×3×100=15000 | 2×50×100=10000 | 25000 |

연산량 ratio는 27.777... 이다. Intermediate matrix는 AB가 2×3=6 entries, BC가 50×100=5000 entries이다. Inputs/output storage를 포함한 peak memory는 이 숫자보다 크다.

[실행 코드](numerics_reference_lab.mjs)는 MAC count를 검증하고 별도의 작은 정수 matrix chain에서 두 순서의 결과가 일치함을 확인했다. 실제 cuTensorNet runtime speedup이 아니며 floating-point associativity 때문에 실제 dtype에서 bitwise identical result를 일반화할 수 없다.

~~~mermaid
flowchart TD
    X[Tensor network] --> P[Candidate contraction paths]
    P --> A[Estimate FLOPs]
    P --> B[Estimate workspace]
    P --> C[Estimate time-to-solution]
    A --> D[Select feasible path]
    B --> D
    C --> D
    D --> E[Plan / optional autotune / execution]
~~~

공식 26.12 overview는 path cost를 FLOP 또는 estimated time-to-solution으로 평가하며 graph partitioning과 slicing/reconfiguration을 사용한다고 설명한다 [2]. 항상 global optimum을 찾는다는 보장은 아니다.

## 3. Slicing과 memory limit

내부 contracted index i를 명시적으로 고정하여 각 slice를 계산하고 결과를 합산하면 intermediate footprint를 낮출 수 있다. 예: C_ab=sum_i A_ai B_ib을 각 i에 대한 outer product로 나누어 합산한다. 모든 slices를 완전하게, 중복 없이 합쳐야 한다.

~~~mermaid
flowchart LR
    A[Network] --> B[Slice index]
    B --> C[Slice 0 contraction]
    B --> D[Slice 1 contraction]
    B --> E[Other slices]
    C --> F[Reduction]
    D --> F
    E --> F
    F --> G[Full result]
~~~

| 설계 고려 | 검증 |
|---|---|
| memory constraint | measured workspace |
| slice count | expected index coverage |
| repeated work | total compute cost |
| parallel scheduling | workload balance |
| accumulation | precision and summation order |
| output reconstruction | exact/reference result |

공식 26.09 overview는 slicing이 memory footprint를 줄일 수 있지만 contraction path에 따라 추가 FLOPs가 발생할 수 있다고 명시한다 [3]. 큰 problem을 GPU memory에 넣을 수 있게 되더라도 latency가 반드시 감소하는 것은 아니다.

## 4. Matrix Product State(MPS)

MPS는 n-site state를 local physical index와 bond indices를 가진 tensor chain으로 표현한다. Uniform bond dimension χ, local dimension d의 단순 storage estimate는 O(n d χ²)이다. 실제 ends, variable bonds, gauge 및 canonical form에 따라 다르다. Entanglement가 커지면 필요한 χ도 매우 커질 수 있다.

Truncation을 위해 SVD의 작은 singular values를 제거하는 경우 discarded weight, normalization, expectation-value error 및 circuit depth dependence를 측정한다. χ를 줄이면 메모리와 runtime이 감소할 수 있지만 approximation error가 증가한다.

## 5. Bell state reference

이상적 Bell state (|00⟩+|11⟩)/sqrt(2):
dense amplitudes [1/sqrt(2),0,0,1/sqrt(2)].
첫 번째 qubit의 computational basis marginal은 [0.5,0.5]이다.

[실행 결과](NUMERICS_REFERENCE_RUN.json)는 두 값 모두 0.4999999999999999로 기록되어 허용오차 내 통과했다. 이는 순수 수학 reference이며 실제 QPU measurement 또는 cuTensorNet state generation이 아니다.

## 6. Correctness와 cost의 acceptance

| metric | 확인 이유 |
|---|---|
| norm | pure-state normalization |
| expectation value | observable correctness |
| marginal probability | probability conservation |
| fidelity | comparison to reference state |
| contraction path | estimated FLOP/workspace |
| slicing | complete coverage |
| truncation error | approximation boundary |
| runtime | planning/autotune/execution separately |

Circuit simulator가 quantum computer의 실제 noise, gate fidelity, hardware calibration을 자동 재현하지 않는다. Simulation method와 noise model의 적용 범위를 명시해야 한다.

## 7. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| TN01 | tensor shapes | modes, extents, strides |
| TN02 | dtype | real/complex precision |
| TN03 | path | mathematical result equivalence |
| TN04 | path cost | FLOP and intermediate estimate |
| TN05 | slicing | coverage and reference sum |
| TN06 | Bell state | analytic marginal |
| TN07 | MPS | normalization and bond dimension |
| TN08 | truncation | fidelity/observable tolerance |
| TN09 | memory | measured workspace |
| TN10 | parallel | slice distribution and reduction |
| TN11 | performance | setup versus execution |
| TN12 | release | simulator scope and accuracy |

## 출처
- [1] [NVIDIA cuTensorNet documentation](https://docs.nvidia.com/cuda/cuquantum/latest/cutensornet/index.html)
- [2] [cuQuantum 26.12.0 cuTensorNet overview](https://docs.nvidia.com/cuda/cuquantum/26.12.0/cutensornet/overview.html)
- [3] [cuQuantum 26.09.0 cuTensorNet overview / slicing](https://docs.nvidia.com/cuda/cuquantum/26.09.0/cutensornet/overview.html)
