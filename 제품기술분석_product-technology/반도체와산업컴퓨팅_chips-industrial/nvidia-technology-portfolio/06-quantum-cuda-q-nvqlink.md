# 06. CUDA-Q·NVQLink·Groq 3 LPX: 양자-고전 컴퓨팅 통합

기준일 2026-12-28. NVIDIA의 공개 소프트웨어와 연구 발표를 독립 검토한다. 양자 hardware, Groq accelerator 및 실제 QEC decoder는 시험하지 않았다. [목차](README.md).

## 1. 왜 GPU 회사가 양자컴퓨팅에 참여하는가

QPU는 quantum gates와 measurement를 수행한다. CPU/GPU 같은 classical computer는 circuit compilation, calibration, optimization, simulation, measurement processing 및 feedback을 담당할 수 있다. noisy physical qubits를 logical qubits로 보호하려면 syndrome 데이터의 지속적 처리와 오류 추정이 필요하다.

CUDA-Q [Q1]는 Python/C++ kernel-based programming model, simulator 및 real QPU backend를 연결하는 플랫폼이다. NVQLink [Q2]는 quantum controller와 computing host 사이의 낮은 지연·높은 처리량 통합을 지원한다. CUDA-Q의 GPU-accelerated simulation은 quantum hardware에서 실행하는 것과 구분한다.

~~~mermaid
flowchart TD
    A[Hybrid application] --> B[CUDA-Q compiler / runtime]
    B --> C[CPU/GPU simulator]
    B --> D[Quantum controller]
    D --> E[QPU]
    E --> F[Measurement / syndrome]
    F --> G[Classical decoder]
    G --> H[Classical correction state / decision]
    H --> D
    I[NVQLink transport] -.-> F
    I -.-> G
~~~

개념도다. QEC correction은 protocol에 따라 Pauli frame 업데이트처럼 classical state로 처리될 수 있으며 물리 gate의 즉시 실행을 항상 요구하지 않는다. 실제 NVQLink topology 및 LPX decoder 내부 구현은 공개 범위를 넘는 미확인 사항이다.

## 2. 시뮬레이션의 메모리 폭발

n개의 qubit pure state를 일반 statevector로 나타내면 2^n complex amplitudes가 필요하다. complex128은 amplitude당 16 bytes.

| qubit count | raw statevector memory |
|---:|---:|
| 25 | 0.5 GiB |
| 30 | 16 GiB |
| 35 | 512 GiB |
| 40 | 16,384 GiB (16 TiB) |

[portfolio_models.py](portfolio_models.py)의 실제 산술 실행. scratch buffers, communication and simulator metadata 제외. 모든 quantum simulation이 statevector를 사용하는 것은 아니다. stabilizer, tensor network, sparse or approximate simulation은 circuit structure에 따라 비용을 줄일 수 있다. density matrix의 일반 dense storage는 4^n complex entries로 더 크다.

~~~mermaid
xychart-beta
    title "Statevector memory, log2 GiB"
    x-axis ["25","30","35","40"]
    y-axis "log2 GiB" -1 --> 14
    line [-1,4,9,14]
~~~

GPU 메모리를 추가해 더 큰 statevector를 저장하더라도 distributed gate operations의 communication과 synchronization이 병목이 될 수 있다.

## 3. QEC와 decoder의 역할

Physical qubit 오류를 직접 측정하면 저장된 quantum information을 손상할 수 있다. QEC는 redundancy 및 stabilizer measurements의 syndrome을 이용해 logical information을 보호한다. Decoder는 syndrome으로부터 가능한 error class/correction을 추정한다.

| 지표 | 의미 |
|---|---|
| physical error probability | 특정 operation/noise model의 오류 |
| logical error probability | encoding/decoding 후 논리적 실패 |
| code distance | 일반적인 code protection parameter |
| syndrome cycle | 반복 측정 주기 |
| decoder latency | input syndrome에서 decision까지 |
| decoder throughput | 단위 시간 syndrome 처리 |
| backlog | 처리되지 않은 syndrome |
| accuracy | 정의된 decoder metric |

Decoder의 latency가 낮더라도 logical error가 높으면 목적을 달성하지 못한다. 반대로 높은 정확도지만 backlog가 지속 증가하면 실시간 통합에 적합하지 않을 수 있다.

### 교육용 classical repetition 예제

독립적인 bit flip probability p에서 3-bit repetition code majority vote가 실패할 확률은 3p²(1−p)+p³. p=0.01이면 0.000298. 1%에서 약 0.0298%로 내려가는 산술 예제다. 이는 양자 surface code가 아니며 phase error, measurement error, correlations 및 leakage를 다루지 않는다.

## 4. 12월 1일 Groq 3 LPX 발표의 해석

NVIDIA의 연구 발표 [Q3]는 Groq 3 LPX를 이용한 QEC decoding에서 최대 5배 accuracy, 거의 14배 속도와 특정 조건에서 physical qubit requirement 20% 이상 감소 가능성을 소개한다. 이 수치는 특정 decoder algorithm, error model, code configuration 및 baseline에 종속된다.

필수 검토 항목:
- baseline decoder와 동일 noise, syndrome data, distance 및 accuracy definition인가?
- latency의 시작/끝은 host copy와 controller response까지 포함하는가?
- tail latency와 sustained throughput을 모두 제공하는가?
- decoder가 inference batching을 사용할 경우 real-time deadline과 충돌하지 않는가?
- leakage/correlated error 및 changing calibration에서 성능은 어떤가?
- 물리 qubit 감소는 실제 장치 실증, numerical simulation 또는 resource estimate 중 무엇인가?

발표를 fault-tolerant quantum computer의 완성이나 quantum advantage의 증명으로 보지 않는다. 이번 조사에서 독립적인 실장 long-duration benchmark 및 decoder code 전체 재현은 확보하지 못했다.

## 5. Classical-quantum control timing

가상 latency 구성: syndrome collection 1.0 μs, transport 0.7 μs, decode 2.0 μs, control handling 0.8 μs → 직렬 총 4.5 μs. pipeline이면 steady-state throughput과 single-event latency를 구분한다. 실제 요구 deadline은 quantum code, hardware cycle 및 control protocol에 의존한다.

NVQLink의 공식 공개 설명은 QEC decoder integration, high-throughput low-latency transport 및 quantum controller ecosystem에 초점을 맞춘다 [Q2]. peak link speed만으로 전체 closed-loop timing을 보장하지 않는다.

## 6. CUDA-Q 최소 회로 학습 예제

아래는 CUDA-Q 공식 developer platform [Q1]을 사용할 때의 작은 Bell-state simulator 예제 형태. 설치 및 CUDA-Q 실행은 NOT_RUN이며 hardware backend를 선택하지 않는다. 버전별 기본 target을 확인하고 simulator 환경에서만 사용한다.

~~~python
import cudaq

@cudaq.kernel
def bell():
    q = cudaq.qvector(2)
    h(q[0])
    x.ctrl(q[0], q[1])
    mz(q)

print(cudaq.sample(bell, shots_count=1000))
~~~

이상적인 noiseless simulator에서 00/11 outcomes가 각각 약 절반으로 기대된다. 실제 1,000 shots의 횟수는 random sampling에 의해 달라진다. Bell correlations만으로 모든 quantum gate의 정확성 또는 오류 정정을 검증할 수 없다.

## 7. Qualification matrix

| ID | 계층 | 증거 |
|---|---|---|
| Q01 | compiler | known circuits and expected outcomes |
| Q02 | simulator | reference numerical consistency |
| Q03 | backend | supported gate set and version |
| Q04 | data format | syndrome/measurement schema |
| Q05 | transport | integrity, throughput and latency |
| Q06 | decoder | matched test dataset and logical error metric |
| Q07 | timing | p99/deadline and backlog |
| Q08 | noise model | sensitivity / scope |
| Q09 | calibration | documented version/measurement |
| Q10 | recovery | approved controller state consistency |
| Q11 | integration | complete timing budget and repeated workloads |
| Q12 | scientific result | reproducible protocol and external review |

## 8. 판단

NVIDIA의 기회는 QPU 자체의 qubit 설계만이 아니라 기존 accelerated computing을 quantum simulation 및 classical control의 병목 해결에 적용하는 것이다. 의미 있는 제품화 지표는 logical error rate, feedback latency, sustained throughput, calibrated real hardware와의 integration이다. GPU-based simulation의 속도를 실제 양자 알고리즘의 advantage로 해석하지 않는다.

## 원문
- [Q1] [CUDA-Q platform](https://developer.nvidia.com/cuda-q)
- [Q2] [NVQLink](https://www.nvidia.com/ko-kr/solutions/quantum-computing/nvqlink/)
- [Q3] [Groq 3 LPX quantum error correction, 2026-12-01](https://blogs.nvidia.com/blog/us-quantum-groq-3-lpx-error-correction/)
- [Q4] [GTC Washington science and quantum announcement](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Accelerates-US-Leadership-With-Infrastructure-Across-Energy-Robotics-Healthcare-and-Quantum-Research/default.aspx)
