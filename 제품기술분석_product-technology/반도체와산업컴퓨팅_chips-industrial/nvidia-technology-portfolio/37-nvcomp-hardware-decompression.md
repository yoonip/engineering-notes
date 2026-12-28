# 37. nvCOMP·Blackwell Decompression Engine — 데이터 이동과 압축 가속

기준일 2026-12-28. 공개 nvCOMP 문서 기반 독립 hardware/software review. 실제 nvCOMP, Blackwell DE 및 GPU data transfer는 NOT_RUN. CPU zlib 참조만 실행했다. [목차](README.md).

## 1. Compression과 decompression을 data path로 본다

nvCOMP는 GPU에서 lossless compression/decompression을 수행하는 library다 [1]. 데이터 성격에 따라 LZ4, Snappy, Deflate/Gzip, Zstandard 및 NVIDIA 최적화 형식 등을 제공한다. 지원 codec과 hardware offload 가능 여부는 별도다.

공식 Blackwell DE FAQ [2]는 dedicated fixed-function decompression engine이 지원되는 Snappy/LZ4/Deflate/Gzip을 처리하며 최대 600 GB/s라는 업체 capability를 설명한다. 해당 수치는 실제 application throughput이 아니다. 데이터 유형, compressed size, input/output path, SKU 및 version에 따라 달라진다.

~~~mermaid
flowchart LR
    A[Compressed source] --> B[Supported transfer path]
    B --> C[Hardware DE or GPU software decoder]
    C --> D[Uncompressed GPU buffer]
    D --> E[Compute workload]
    F[Metadata / output-size validation] -.-> C
~~~

DE는 지원된 조건에서 SM의 decompression workload를 덜어줄 수 있다. 모든 nvCOMP algorithm을 DE가 직접 실행한다는 뜻은 아니다.

## 2. Codec의 개념적 차이

| format | 개념 | 검증 질문 |
|---|---|---|
| LZ4/Snappy | 반복 byte sequence의 compact representation | compression ratio and throughput |
| Deflate | LZ77와 Huffman coding 결합 | interoperability and valid streams |
| Gzip | Deflate를 wrapping하는 container | header/trailer and CRC |
| Zstandard | LZ-based / entropy coding | codec level and support |
| Cascaded | structured/tabular data에 맞는 접근 | column types and compression ratio |
| GDeflate | parallel GPU decode에 맞게 bitstream layout을 바꾼 형식 | matching decoder and compatibility |

GDeflate가 Deflate와 유사한 compression ratio를 목표로 한다고 해서 같은 bitstream format은 아니다 [3]. 기존 file/codec consumer의 compatibility를 확인한다.

## 3. Compression의 손익분기 계산

Uncompressed U bytes, compressed C bytes, transfer bandwidth B, decompression throughput D (uncompressed output bytes/s 가정).
- uncompressed transfer: U/B
- serial compressed path: C/B + U/D
- 완전 overlap의 이상적 근사: max(C/B, U/D), setup 및 fill/drain 제외.

가상 U=10 GB, C=2.5 GB, B=25 GB/s, D=200 GB/s:
| 경로 | 계산 latency |
|---|---:|
| raw | 400 ms |
| compressed transfer | 100 ms |
| decompression | 50 ms |
| serial compressed total | 150 ms |
| ideal overlap term | 100 ms |

가정한 speedup 2.67x(serial) 또는 4x(ideal overlap)는 실제 nvCOMP/DE benchmark가 아니다. Compression 자체에 필요한 계산 비용, file read, CRC 및 buffer allocation을 추가하면 end-to-end gain이 바뀐다.

~~~mermaid
flowchart TD
    A[Input data] --> B[Compression ratio and format]
    B --> C[Transfer time]
    B --> D[Decoder time / workspace]
    C --> E[Critical path with overlap]
    D --> E
    E --> F[Correct bytes and useful throughput]
~~~

## 4. 실제 CPU 실험: 데이터 유형별 압축 차이

[accelerator_models.py](accelerator_models.py)에서 Python 표준 라이브러리 zlib, deterministic random seed=28, 4,096-byte input을 사용했다.
| payload | 원본 | zlib 압축 후 | CRC32(원본) |
|---|---:|---:|---|
| abcd 반복 | 4096 B | 31 B | cb597eaf |
| pseudo-random bytes | 4096 B | 4107 B | edab69ca |

두 경우 모두 decompressed bytes가 원본과 일치한다. 반복 입력은 약 132.13x 압축, random input은 11 B 증가했다. 이 값은 CPU zlib의 단일 synthetic sample이며 nvCOMP compression ratio, GPU timing 또는 real data result가 아니다.

## 5. Batched compression과 buffer 관리

압축된 output length는 chunk마다 달라질 수 있다. API의 maximum output size, actual output length, input/output buffer ownership, workspace 및 completion을 구분한다. Decompression output size가 metadata와 맞는지 확인하고 application이 허용한 범위를 초과하는 데이터는 처리하지 않는다.

| 관측 | 중요성 |
|---|---|
| exact byte compare | lossless correctness |
| CRC | accidental corruption detection, not cryptographic authentication |
| original/compressed length | capacity and ratio |
| codec/version | format interoperability |
| completion | consumer visibility |
| workspace | memory footprint |
| throughput | compressed-input vs uncompressed-output denominator |

이 문서는 압축 라이브러리 취약점 재현이나 비정상 데이터로 제3자 서비스를 공격하는 방법을 포함하지 않는다.

## 6. Qualification matrix

| ID | 시험 | evidence |
|---|---|---|
| CP01 | support | exact GPU, SDK, codec path |
| CP02 | empty/small | documented behavior |
| CP03 | repeated/random | exact round-trip |
| CP04 | chunk boundaries | size and output offsets |
| CP05 | format | compatible reference decoder |
| CP06 | error handling | documented local error contract |
| CP07 | resource | workspace and buffers |
| CP08 | throughput | input/output bytes and time |
| CP09 | concurrency | compute overlap and tail |
| CP10 | release | integrity and end-to-end gain |

## 출처
- [1] [NVIDIA nvCOMP documentation](https://docs.nvidia.com/cuda/nvcomp/)
- [2] [Decompression Engine FAQ](https://docs.nvidia.com/cuda/nvcomp/decompression_engine_faq.html)
- [3] [GDeflate format](https://docs.nvidia.com/cuda/nvcomp/gdeflate.html)
