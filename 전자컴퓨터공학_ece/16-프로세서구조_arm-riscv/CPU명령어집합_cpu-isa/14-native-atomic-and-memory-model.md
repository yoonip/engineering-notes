# 14. 실제 멀티스레드 C11 원자 연산과 메모리 순서 실습

[목차](README.md) · [08장 메모리 모델](08-memory-ordering-and-dma.md) · [C 소스](atomic_host_lab.c) · [실행 로그](atomic_host_result.txt)

## 1. 이 실습에서 무엇을 실행했는가

호스트 x86-64 Linux에서 GCC 14.2.0, pthread, C11 atomic 및 UBSan을 사용하여 실행했다. CPU의 실제 user-space 명령과 OS thread scheduling을 활용하지만 물리 ARM/RISC-V target test는 아니다. 각 thread가 같은 initialized atomic counter를 갱신한 경우와 두 thread가 일반 payload를 release/acquire handshake로 전달한 경우를 분리하였다.

![실제 atomic counter 결과](figures/21-atomic-counter.svg)

| 항목 | 예상 | 관측 |
|---|---:|---:|
| Worker 수 | 4 | 4개 생성 및 join 성공 |
| worker당 increment | 100000 | 프로그램에 지정 |
| 최종 atomic counter | 400000 | 400000 |
| 메시지 전달 | 20000 | 20000회 완료 |
| payload mismatch | 0 | 0 |

실행 출력:

~~~text
atomic increments: expected=400000 actual=400000
message transfers: 20000 mismatches=0
PASS native host only
~~~

## 2. Atomic RMW와 lost update

~~~mermaid
flowchart TD
  A["counter = 0"] --> B["Thread A loads 0"]
  A --> C["Thread B loads 0"]
  B --> D["A computes 1"]
  C --> E["B computes 1"]
  D --> F["A writes 1"]
  E --> G["B writes 1"]
  F --> H["Lost update: example final 1"]
  G --> H
~~~

위는 개념적인 non-atomic load/add/store 경쟁의 그림이다. C의 일반 공유변수로 이 상황을 재현하면 data race에 의한 UB가 되므로 실습은 그런 코드를 실행하지 않는다. C11 atomic_fetch_add_explicit는 특정 atomic 객체에 대해 read-modify-write를 수행한다. counter 이외의 메모리를 동기화할 필요가 없는 단순 집계이므로 memory_order_relaxed를 사용했다. join 후 값을 읽어 종료한 worker의 전체 결과를 확인한다.

| ISA | 원자 increment의 가능한 명령 구현 |
|---|---|
| x86-64 | LOCK ADD/XADD 등 |
| AArch64 | exclusive load/store loop 또는 LSE LDADD 계열 |
| A32/T32 | LDREX/STREX 계열 및 필요 barrier |
| RISC-V | AMOADD 또는 LR/SC sequence |

Compiler는 target extension, operand width, alignment 및 atomic ordering을 고려하여 instruction이나 helper를 선택할 수 있다. 이 표는 모든 compiler 버전의 고정 mapping이 아니다. [04장 실제 compile mapping](04-lab.md) 참고.

## 3. 왜 반복 메시지 전달에는 두 방향 동기화가 필요한가

![반복 release/acquire ownership](figures/22-repeated-handshake.svg)

단일 slot payload를 반복 재사용한다. producer가 ready=0을 acquire로 관측한 뒤 payload를 write하고 ready=1을 release store한다. consumer는 ready=1을 acquire load로 확인한 뒤 payload를 read하고 ready=0을 release store한다. 다음 producer write는 consumer의 해당 read가 완료된 뒤 이루어지도록 반대 방향의 synchronization도 필요하다.

| 단계 | 스레드 | 동작 | 근거 |
|---|---|---|---|
| 1 | P | ready==0 acquire | 최초 초기 상태 또는 이전 C의 release |
| 2 | P | payload write | producer가 slot 소유 |
| 3 | P | ready=1 release | 새 데이터 게시 |
| 4 | C | ready==1 acquire | producer publication 관측 |
| 5 | C | payload read/compare | happens-before로 write 보호 |
| 6 | C | ready=0 release | slot 반환, 다음 write 전 read 완료 |

payload는 non-atomic이지만 위의 정확한 single-producer/single-consumer handshake와 lifetime에서 서로의 conflicting accesses가 happens-before로 정렬된다. multiple producer/consumer, buffer resize, timeout cancellation 등을 추가할 때는 protocol을 다시 검증해야 한다.

## 4. C 모델과 ISA memory model의 관계

C 언어의 data race, happens-before 및 atomic modification order를 먼저 만족해야 한다. 그 위에서 compiler가 ISA의 메모리 ordering 명령 및 constraints로 매핑한다. Hardware litmus test는 특정 ISA의 allowed outcome set을 실험하며 C11 프로그램의 assertion만으로 ISA memory model 전체를 검증할 수 없다.

| Litmus | 핵심 질문 |
|---|---|
| SB (Store Buffering) | 서로 store 후 상대 load; 두 결과가 0일 수 있는가? |
| MP (Message Passing) | flag 관측 뒤 data가 올바르게 게시되는가? |
| LB (Load Buffering) | 서로 load 후 store의 관측 가능한 순서는? |
| IRIW | 독립 writer의 두 store를 observer들이 어떤 순서로 관측하는가? |

각각의 allowed set은 precise ISA model, access 종류, fences, C/assembly harness에 따라 달라진다. 이 문서는 위 네 litmus의 전체 formal model을 실행하지 않았으며, 실제 실행한 것은 counter와 repeated message handshake다.

## 5. 재현 및 측정의 한계

Linux/WSL 환경에서:

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined \
    -pthread atomic_host_lab.c -o atomic_host_lab
timeout 20 ./atomic_host_lab
~~~

실행한 C 소스의 Git blob ID: 71e9db2c3a43aa97b1e6718cf3489aaace134753. 실행 로그 Git blob ID: 605adc9169603761945ebce08ef5bda2afb9b2c4. UBSan은 data race detector가 아니며 이번 실행은 ThreadSanitizer를 사용하지 않았다. 결과가 일치하는 것은 이 환경에서의 관측이며 weak memory ordering의 모든 허용 interleaving이나 progress를 증명하지 않는다. timed run, CPU affinity, PMU, latency/throughput은 별도 실험이 필요하다. 종료되지 않는 경우 timeout으로 실패를 구분한다.

## 6. Post-Silicon 실무 적용

- single-thread baseline과 multi-thread contention을 분리한다.
- CPU-only coherent normal memory를 먼저 사용한다.
- disassembly, feature/ABI, atomic alignment, OS scheduling을 기록한다.
- DMA device와 CPU를 동기화할 때 C atomic만으로 해결하려 하지 말고 platform DMA ownership 및 memory attributes를 확인한다.
- 실제 ARM/RISC-V target에서는 해당 ISA memory model과 OS mapping을 다시 검토하고 동일 코드의 native 실행 증거를 보존한다.

[Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html) · [RISC-V RVWMO](https://docs.riscv.org/reference/isa/unpriv/rvwmo.html) · [Arm documentation](https://developer.arm.com/documentation)
