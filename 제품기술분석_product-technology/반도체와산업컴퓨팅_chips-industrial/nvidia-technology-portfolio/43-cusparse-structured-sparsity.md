# 43. cuSPARSE·cuSPARSELt — 희소 행렬과 2:4 Sparse Tensor Core

기준일 2026-12-29. 공개 cuSPARSE 13.5 및 cuSPARSELt 자료 기반 독립 리뷰. 실제 GPU sparse matrix kernel/pruning/compression은 NOT_RUN. [목차](README.md).

## 1. Unstructured sparsity와 structured sparsity

| 종류 | 특징 | 주된 목적 |
|---|---|---|
| unstructured | arbitrary zero pattern | scientific matrices and sparse graphs |
| block sparse | submatrix block pattern | regular processing of sparse blocks |
| fine-grained 2:4 | each selected group has at least two zeros | supported Sparse Tensor Core GEMM |

cuSPARSE는 CSR/COO 등 sparse data structures를 사용하는 SpMV/SpMM 등 여러 operation을 제공한다 [1]. cuSPARSELt는 구조적 50% sparsity를 사용하는 matrix-matrix operations에 특화된다 [2]. 일반적인 50% sparse matrix가 2:4 hardware constraint를 자동으로 충족하는 것은 아니다.

## 2. CSR data structure

A=[[2,0,3],[0,0,0],[0,4,0]].
0-based CSR:
- values=[2,3,4]
- column indices=[0,2,1]
- row offsets=[0,2,2,3]

~~~mermaid
flowchart LR
    A[Row 0] --> B[Offsets 0..2]
    C[Row 1] --> D[Offsets 2..2: empty]
    E[Row 2] --> F[Offsets 2..3]
    B --> G[Column indices and values]
    F --> G
~~~

x=[1,2,3]이면 A x=[11,0,8]. [실행 코드](numerical_reference.py)에서 empty row와 invalid column index도 테스트했다.

CSR의 필수 조건은 offsets 길이 rows+1, 첫 값 index base, 마지막 값 index base+nnz, monotonic offsets, valid column indices다. cuSPARSE 문서에서 duplicate indices가 있는 경우 correctness가 항상 보장되지 않는다고 명시한다 [1]. 이 CPU reference는 중복 값을 합산하므로 실제 library의 duplicate behavior를 대체하지 않는다.

## 3. Storage cost와 sparsity break-even

m×n dense FP32: 4mn bytes. CSR FP32 values, 32-bit indices와 offsets의 단순 저장량은 8nnz+4(m+1) bytes. m=n=10,000일 때 dense는 400 MB.

| density | nnz | CSR raw bytes |
|---:|---:|---:|
| 1% | 1M | 8.04 MB |
| 10% | 10M | 80.04 MB |
| 50% | 50M | 400.04 MB |

Storage만의 break-even은 큰 matrix에서 약 50% density. 하지만 sparse access의 irregular reads, gather, row imbalance 및 metadata 때문에 dense kernel 대비 runtime break-even은 별도로 측정한다. 64-bit indices를 사용하면 storage가 더 늘 수 있다.

## 4. SpMV와 SpMM의 차이

SpMV: y=A x, approximate 2nnz FLOP. FP32 value+32bit index만 읽어도 약 8nnz bytes, vector gathers/output/offset 제외하면 intensity ≤0.25 FLOP/B의 단순 모델이다. SpMM에서 같은 sparse entry를 여러 dense columns에 재사용하면 intensity가 높아질 수 있다.

CSR의 row lengths가 크게 다르면 warp/block workload imbalance가 발생할 수 있다. SELL은 일정한 slice의 row lengths에 맞춘 padding을 사용하고 BSR은 block 단위 구조를 표현한다. 적절한 format은 pattern과 target kernel에 따라 다르다.

## 5. 2:4 structured sparsity

NVIDIA는 Ampere에서 선택된 연속 4개 값 중 최소 2개가 0이 되는 구조를 도입했다 [3].
| group | valid 2:4 example |
|---|---|
| [1,0,2,0] | yes |
| [0,0,0,3] | yes |
| [1,2,3,0] | no |
| [1,1,1,1] | no |

[CPU model](numerical_reference.py)은 해당 간단한 group 조건을 검사했다. 실제 cuSPARSELt의 layout, transpose, alignment, datatype별 grouping 및 compression metadata는 공식 API의 prune/check 기능을 확인해야 한다.

~~~mermaid
flowchart LR
    A[Dense weight matrix] --> B[Apply permitted structured pruning]
    B --> C[Check sparse pattern]
    C --> D[Compressed values and metadata]
    D --> E[Supported sparse GEMM]
    E --> F[Compare pruned dense reference and task quality]
~~~

계산량을 건너뛰는 sparse Tensor Core의 theoretical effective throughput은 지원되는 조건에서 dense 대비 최대 2배 수준으로 설명되지만, 실제 model end-to-end speedup과 동일하지 않다. Compression, metadata, unsupported layers, scheduling 및 품질 복원 비용을 포함한다.

## 6. Accuracy 검증: pruning error와 execution error

Original dense model과 pruned model의 차이는 pruning-induced quality change다. Pruned dense computation과 sparse hardware computation 사이 차이는 execution/precision correctness다. 두 기준을 분리하지 않으면 잘못된 kernel과 예상 pruning 오차를 구별할 수 없다.

| 단계 | 검증 |
|---|---|
| original | baseline model quality |
| pruning | supported structural constraints |
| retraining | approved quality recovery |
| compression | logical sparse values and layout |
| sparse execution | pruned dense reference |
| deployment | useful throughput, quality and memory |

## 7. Qualification matrix

| ID | 검사 | evidence |
|---|---|---|
| SP01 | shape/nnz | matrix metadata |
| SP02 | CSR offsets | valid base and monotonicity |
| SP03 | empty rows | exact output |
| SP04 | indices | range and unique/canonical policy |
| SP05 | SpMV/SpMM | dense reference |
| SP06 | format conversion | same logical matrix |
| SP07 | 2:4 groups | documented orientation and check |
| SP08 | compressed operand | reference and supported metadata |
| SP09 | dtype | numerical tolerance |
| SP10 | performance | density/pattern/matrix size |
| SP11 | model quality | original vs pruned evaluation |
| SP12 | release | end-to-end benefit and correctness |

## 원문
- [1] [cuSPARSE 13.5](https://docs.nvidia.com/cuda/cusparse/index.html)
- [2] [cuSPARSELt documentation](https://docs.nvidia.com/cuda/cusparselt/index.html)
- [3] [Exploiting Ampere Structured Sparsity with cuSPARSELt, 2020-12-08](https://developer.nvidia.com/blog/exploiting-ampere-structured-sparsity-with-cusparselt/)
