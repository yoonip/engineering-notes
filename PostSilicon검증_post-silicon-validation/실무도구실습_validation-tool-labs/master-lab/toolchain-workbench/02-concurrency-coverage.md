# 02. C11 동시성, 오류 주입, CTest, 실제 coverage

[목차](README.md) · [실행 C 코드](queue_test.c)

## 단일 스레드의 ring model을 왜 확장하는가

DMA descriptor ring, command queue, completion queue에서는 producer와 consumer가 동시에 움직이는 경우가 많다. 단일 스레드에서 head/tail wraparound를 확인하는 것만으로는 CPU 간 데이터 공개와 동시성 문제를 학습하기 어렵다. 이번 코드는 실제 POSIX pthread 두 개로 C11 SPSC(single producer, single consumer) 큐를 검증한다.

~~~mermaid
flowchart LR
  P["Producer thread: packet"] --> S["Write ring slot"]
  S --> T["Release-store tail"]
  T --> A["Acquire-load tail"]
  A --> C["Consumer reads slot"]
  C --> H["Release-store head"]
  H --> R["Producer acquire-load head"]
~~~

이는 CPU 간 C11 ordinary RAM 공유 예제다. PCIe endpoint, DMA engine, MMIO, hardware cache maintenance의 구현이 아니다. 실제 device descriptor는 driver DMA API, platform ordering, descriptor ownership 및 interrupt semantics를 따른다.

## 큐의 규칙

capacity=64이지만 빈 상태와 가득 찬 상태를 구분하기 위해 한 칸을 비워 실제 최대 저장 수는 63이다. head는 consumer가 다음 읽을 위치, tail은 producer가 다음 쓸 위치다.

| 상태 | 조건 |
| --- | --- |
| empty | head == tail |
| full | (tail + 1) % capacity == head |
| push | 슬롯에 쓰고 tail 공개 |
| pop | 슬롯을 읽고 head 공개 |

producer만 tail을 쓰고 consumer만 head를 쓴다. own index load는 relaxed이며 상대방이 공개한 index는 acquire로 읽는다. release와 대응 acquire는 선행 ordinary memory access의 synchronization을 구성한다. 둘 이상의 producer/consumer로 확장하면 동일한 보장이 성립하지 않는다. C11 atomic이 항상 lock-free라는 뜻도 아니다.

~~~c
/* Producer only; queue_test.c excerpt */
unsigned t = atomic_load_explicit(&q->tail, memory_order_relaxed);
unsigned next = (t + 1u) % CAPACITY;
if (next == atomic_load_explicit(&q->head, memory_order_acquire))
    return false;
q->slots[t] = p;
atomic_store_explicit(&q->tail, next, memory_order_release);
~~~

volatile만 사용하면 C11 data race나 happens-before 관계가 해결되지 않는다. compiler barrier, CPU barrier, device ordering, cache coherency, atomic memory order는 목적이 다르다. 실제 SoC에서는 Arm memory model, kernel barriers, DMA API를 별도로 검토한다.

## 정상과 오류 검출

| 시험 | 검사 기준 |
| --- | --- |
| unit | empty, 63개 push, full 거절, FIFO, 32회 반복 wraparound |
| negative | 잘못된 tag와 sequence 검출 |
| threaded | 두 스레드, 100,000 packet의 순서와 tag 검사, 종료 후 empty |

tag는 sequence로 계산하는 교육용 결정적 값이며 암호학적 보호나 독립적인 완전한 golden reference는 아니다. negative test는 의도된 불일치를 찾아낸 경우 PASS이다.

~~~bash
./manual-gcc/queue_test unit
./manual-gcc/queue_test negative
./manual-gcc/queue_test threaded
ctest --test-dir manual-gcc -R threaded --output-on-failure
~~~

CTest TIMEOUT 20초는 호스트 시험 종료 제한이다. 실제 장비 복구 mechanism이 아니다. 반복하더라도 모든 interleaving, 약한 메모리 순서 아키텍처, starvation을 증명할 수 없다.

## GCC gcov

~~~bash
cd manual-gcc
gcov -b -c -o CMakeFiles/queue_test.dir/queue_test.c.o ../queue_test.c
gcov -b -c -j -o CMakeFiles/queue_test.dir/queue_test.c.o ../queue_test.c
~~~

--coverage는 GCC profile/coverage 관련 옵션을 활성화하고 링크 runtime을 연결한다. .gcno는 컴파일 시 생성되는 정보, .gcda는 실행 중 기록되는 profile 데이터다. -b는 branch, -c는 branch counts, -j는 지원 버전에서 압축 JSON을 출력한다. 동일한 build의 source/object를 사용한다. 계측된 코드의 실행 시간은 원래 workload 성능과 구분한다.

실제 결과:

~~~
Lines executed:93.51% of 77
Branches executed:100.00% of 70
Taken at least once:68.57% of 70
~~~

Branches executed 100%와 모든 branch outcome이 실행된 것은 다르다. Taken at least once를 같이 본다. 미실행 line/branch는 오류 처리와 parameter validation 등 추가 시험의 후보이다. 이 교육용 C 소스의 coverage이며 실리콘 요구사항 coverage가 아니다.

## LLVM source-based coverage

~~~bash
llvm-profdata merge -sparse manual-clang/*.profraw \
  -o manual-clang/merged.profdata
llvm-cov report manual-clang/queue_test \
  -instr-profile=manual-clang/merged.profdata
llvm-cov show manual-clang/queue_test \
  -instr-profile=manual-clang/merged.profdata
llvm-cov export manual-clang/queue_test \
  -instr-profile=manual-clang/merged.profdata > manual-clang/coverage.json
~~~

Clang -fprofile-instr-generate와 -fcoverage-mapping을 사용한다. llvm-cov는 source region/function/line/branch 등을 제공한다. 실제 배치에서 report와 export를 사용했으며 show는 별도 예시다.

| LLVM 실제 항목 | 결과 |
| --- | --- |
| lines | 89/96 (92.71%) |
| branches | 48/70 (68.57%) |

GCC 72/77과 LLVM 89/96은 coverage 모델과 line denominator가 다르다. 낮은 쪽이 불량 compiler라고 결론 내리지 않는다. code coverage를 제품 요구사항 coverage로 바꾸지도 않는다.

## Sanitizer / Static Analyzer

~~~bash
cmake -S . -B manual-san -G Ninja -DCMAKE_C_COMPILER=clang \
  -DCMAKE_BUILD_TYPE=Debug -DLAB_INSTRUMENT=sanitize
cmake --build manual-san
ctest --test-dir manual-san --output-on-failure
clang --analyze -std=c11 -pthread queue_test.c -o queue-analysis.plist
~~~

ASan은 지원되는 메모리 오류, UBSan은 선택된 undefined behavior를 찾아낸다. -fno-sanitize-recover=all은 검출된 오류를 실패로 처리한다. Clang static analyzer는 정적 분석 후보를 생성하지만 모든 버그를 검출하지 않는다. 이번 ASan/UBSan의 세 시험과 clang --analyze 명령이 완료됐다. ThreadSanitizer는 이번 배치에 포함하지 않았다.

## 제품 validation으로 확장

queue depth, wrap, sequence, timeout, recovery, error completion을 요구사항으로 정의한다. software unit test와 실제 DMA test를 구분하고, 실제 DMA ownership, cache maintenance, MMIO accessor, device reset, IRQ, completion의 별도 evidence를 수집한다.

공식 자료: [gcov](https://gcc.gnu.org/onlinedocs/gcc/Gcov.html), [LLVM Source-Based Coverage](https://clang.llvm.org/docs/SourceBasedCodeCoverage.html), [ASan](https://clang.llvm.org/docs/AddressSanitizer.html), [UBSan](https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html), [Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html), [Linux DMA API](https://docs.kernel.org/core-api/dma-api-howto.html).
