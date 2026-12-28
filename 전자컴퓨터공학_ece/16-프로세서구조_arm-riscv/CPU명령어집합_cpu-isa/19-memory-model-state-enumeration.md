# 19. 메모리 순서의 허용 결과를 상태 공간으로 직접 계산하기

[목차](README.md) · [08장 memory ordering](08-memory-ordering-and-dma.md) · [실제 모델 소스](memory_order_model.mjs) · [결과 JSON](memory_order_model_results.json)

## 1. SC와 TSO는 무엇이 다른가

Sequential Consistency(SC)는 각 processor의 program order를 유지하는 하나의 전역 순서로 memory operations를 설명할 수 있다는 추상 모델이다. TSO의 일반적인 교육용 operational model에서는 각 processor의 store가 FIFO buffer를 통해 나중에 shared memory에 반영되고 load는 자기 buffer의 같은 주소에 대한 최신 store를 forwarding할 수 있다. 따라서 다른 주소에 대한 store→load가 다른 processor의 관측에서는 완화될 수 있다.

실제 x86 memory ordering은 memory type, instruction, non-temporal/locked accesses 등 추가 규칙이 있다. Arm과 RISC-V의 formal memory model은 이 단순 FIFO 모델과 같지 않다. 이 실습에서는 normal-memory 형태의 소규모 SC/TSO toy model만 다룬다.

## 2. Store Buffering(SB)

![SB concept](figures/31-store-buffering.svg)

~~~text
Initial x=0, y=0

P0: store x=1        P1: store y=1
    r0=load y            r1=load x
~~~

SC에서 r0=r1=0을 얻으려면 P0 store x < P0 load y < P1 store y < P1 load x < P0 store x의 순환이 필요하다. 모순이므로 제외된다. TSO toy model에서는 두 store가 각자의 FIFO에 대기한 동안 서로의 주소를 읽어 (0,0)이 가능하다.

## 3. State enumeration 방식

~~~mermaid
flowchart TD
 A["Initial PC, shared memory, FIFOs, registers"] --> B["Enumerate enabled transitions"]
 B --> C["Execute next instruction OR flush one FIFO head"]
 C --> D["Deduplicate state"]
 D --> E{"Both threads done and buffers empty?"}
 E -->|"No"| B
 E -->|"Yes"| F["Collect register outcome"]
~~~

- 두 thread의 instruction order는 각자 유지된다.
- SC store는 곧바로 shared memory에 반영된다.
- TSO store는 thread FIFO에 enqueue되고 flush transition에서 가장 오래된 entry부터 반영된다.
- Load는 자기 FIFO에 같은 주소가 있으면 최신 값을 forwarding하고 없으면 shared memory를 읽는다.
- Full fence toy operation F는 해당 thread FIFO가 비기 전까지 실행되지 않는다.
- 모든 program instructions와 buffer flush가 끝난 상태에서 read registers를 수집한다.

실행 환경에서 직접 모든 reachable state를 순회했다. 실제 CPU의 observed frequency가 아니라 가능한 model outcomes를 찾는 유한 exhaustive enumeration이다.

## 4. 결과

![SB allowed outcomes](figures/32-litmus-outcomes.svg)

| Litmus | Model | Reachable states | Outcome count | Outcome tuples |
|---|---|---:|---:|---|
| SB | SC | 13 | 3 | (0,1) (1,0) (1,1) |
| SB | TSO | 34 | 4 | (0,0) (0,1) (1,0) (1,1) |
| SB_fenced | SC | 22 | 3 | (0,1) (1,0) (1,1) |
| SB_fenced | TSO | 31 | 3 | (0,1) (1,0) (1,1) |
| MP | SC | 13 | 3 | (0,0) (0,1) (1,1) |
| MP | TSO | 23 | 3 | (0,0) (0,1) (1,1) |
| own_forward | SC | 8 | 2 | (1,0) (1,1) |
| own_forward | TSO | 12 | 2 | (1,0) (1,1) |

MP는 (flag,data), 나머지는 (r0,r1) 순서다. SB에서 SC는 (0,0)을 제외하고 TSO는 허용했다. 두 thread의 store/load 사이에 full fence를 넣은 SB_fenced는 toy TSO에서도 (0,0)을 제외했다. 이 결과는 모델 구현의 범위에서 성립한다.

MP에서는 producer store x=data, store y=flag 순서, consumer load y 후 load x. TSO FIFO flush 순서 및 in-order loads에 따라 flag=1,data=0 outcome은 이 모델에서 도달하지 않는다. 실제 C에서는 data race가 없어야 하며 release/acquire 등 언어 수준의 synchronization을 먼저 적용한다. 일반 C non-atomic 공유변수로 litmus를 실행하면 결과 해석이 무효가 될 수 있다.

own_forward는 P0가 x=1을 store하고 자기 x를 load, P1은 x를 load한다. P0의 load는 모델에서 반드시 1. P1은 timing에 따라 0 또는 1.

## 5. 모델 vs 실제 hardware를 엄격히 분리

| 구분 | 이번 시험 |
|---|---|
| 상태 공간의 toy SC/TSO 결과 | 실행 완료 |
| SB, SB_fenced, MP, own forwarding 4 litmus | 실행 완료 |
| formal x86/Arm/RVWMO CAT model | NOT RUN |
| actual multicore litmus timing / forbidden observation | NOT RUN |
| ISA compliance or silicon validation | NOT RUN |

Node.js가 설치된 환경에서 node memory_order_model.mjs를 실행하면 JSON을 생성한다. 이번 작업에서는 동일 JS 함수를 실행 환경에서 직접 실행했고 별도 Node process는 실행하지 않았다. 상태 key는 이 소규모 프로그램의 구조에 맞춰 JSON serialization을 이용한다. 큰 프로그램에서는 state explosion이 발생하고 partial-order reduction 등의 기법이 필요할 수 있다.

## 6. 정식 검증으로 확장할 때

Architecture official model을 고정하고 herdtools7 등의 적절한 formal tooling으로 allowed outcome을 생성한다. 실제 hardware에서는 target ISA에 맞는 litmus harness, memory attributes, affinity, initialization barrier, synchronization 및 수집 방법을 명시한다. Allowed outcome을 실제에서 한 번도 못 보았다고 해서 금지된 결과로 판단하지 않는다. 반대로 forbidden outcome의 관측은 compiler/assembler, test harness, model revision 및 memory type까지 재검증한 뒤 조사한다.

공식 자료: [RISC-V RVWMO](https://docs.riscv.org/reference/isa/unpriv/rvwmo.html) · [Intel SDM](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) · [Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html) · [herdtools7](https://github.com/herd/herdtools7).
