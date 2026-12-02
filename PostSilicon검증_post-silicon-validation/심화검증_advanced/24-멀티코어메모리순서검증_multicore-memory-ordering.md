# 멀티코어 메모리 순서 검증 | Multicore Memory Ordering

[학습 목차](../README.md) · [메모리 계층과 주소](../기초와실무_core/03-메모리계층과주소_memory-systems.md) · [시스템 C와 바이너리 읽기](../기초와실무_core/13-시스템C와바이너리_systems-c-and-binaries.md)

두 코어가 서로 다른 주소에 값을 저장한 뒤 상대 주소를 읽습니다. 양쪽 모두 상대가 쓰기 전의 값을 읽을 수 있을까요? 답은 해당 ISA의 메모리 모델과 사용한 명령에 달려 있습니다. 같은 주소에 대한 캐시 일관성과 서로 다른 주소의 결과가 보이는 차례를 나누면 이유를 알 수 있습니다.

## 어떤 규칙을 적용하는지 먼저 정합니다

| 규칙 | 질문 | 확인할 자료 |
| --- | --- | --- |
| 원자성 | 관측한 읽기·쓰기의 일부만 보일 수 있습니까? | 접근 폭과 정렬, 메모리 종류, 언어 원자 연산과 ISA의 보장 범위 |
| 캐시 일관성 | 여러 코어가 같은 주소를 읽고 쓸 때 같은 주소의 변경을 어떤 순서로 관측합니까? | 캐시 가능·공유 속성, 일관성 도메인, 주소 매핑 |
| 메모리 순서 | 여러 주소에 대한 읽기·쓰기는 어떤 순서로 관측할 수 있습니까? | ISA 메모리 모델, 배리어·원자 명령, 언어 수준의 동기화 |
| 소유권과 수명 | 어느 주체가 언제 데이터를 다시 쓸 수 있습니까? | 준비·완료 신호, 슬롯 재사용 규칙, 메모리의 생존 기간 |

x86-64의 일반 write-back 메모리, AArch64의 일반 공유 메모리, RISC-V의 RVWMO나 Ztso는 서로 다른 규칙을 사용합니다. 일반 메모리의 예를 장치 레지스터(MMIO)나 DMA 버퍼에 그대로 적용하면 안 됩니다. 장치와 CPU 사이의 순서를 확인할 때는 I/O 접근자, DMA 계약, 장치의 메모리 속성도 봅니다. C에서는 소스가 사용하는 원자 연산과 스레드 사이의 데이터 경쟁을 별도로 확인합니다. [Intel SDM Vol. 3A, 8.2 Memory Ordering](https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html) · [Arm AArch64 메모리 모델과 배리어](https://documentation-service.arm.com/static/62a304f231ea212bb662321d#page=20) · [RISC-V RVWMO](https://docs.riscv.org/reference/isa/unpriv/rvwmo.html) · [RISC-V Ztso v1.0](https://docs.riscv.org/reference/isa/v20260120/unpriv/ztso-st-ext.html) · [Linux 메모리 배리어와 장치 접근](https://docs.kernel.org/core-api/wrappers/memory-barriers.html)

## 작은 순서 시험 · 양쪽 읽기가 모두 0인 경우

리트머스 시험(litmus test)은 관측하고 싶은 순서 하나를 짧은 명령으로 고립시킨 예입니다. 다음 Store Buffering 예에서 `X=0`, `Y=0`으로 시작하며, 두 주소는 일반 공유 메모리의 서로 다른 위치입니다. 표는 C 소스가 아니라 각 코어에 부여한 ISA 수준 동작의 개념도입니다.

| 각 코어의 실행 순서 | 코어 0 | 코어 1 |
| --- | --- | --- |
| 1 | X에 1 쓰기 | Y에 1 쓰기 |
| 2 | Y 읽어 r0에 저장 | X 읽어 r1에 저장 |

순차 일관성(SC) 모형에서는 각 코어의 프로그램 순서를 유지한 하나의 전체 순서를 만들 수 있어야 합니다. 코어 0이 Y에서 0을 보려면 `Y 읽기 < Y 쓰기`여야 하고, 코어 1이 X에서 0을 보려면 `X 읽기 < X 쓰기`여야 합니다. 프로그램 순서와 합치면 `X 쓰기 < Y 읽기 < Y 쓰기 < X 읽기 < X 쓰기`라는 순환이 생깁니다. 전체 순서에는 이런 순환이 있을 수 없으므로 결과 `(r0, r1) = (0, 0)`은 SC에서 금지됩니다.

x86-TSO의 스토어 버퍼 모형에서는 두 코어의 쓰기가 각자의 버퍼에 남은 동안 상대 주소를 읽을 수 있습니다. 이 동작이 허용되는 이유를 보여 주는 시간표입니다. 실제 CPU 내부의 모든 파이프라인 사건을 나타내는 그림은 아닙니다. [Sewell 등, x86-TSO 원 논문, Store Buffering](https://www.cl.cam.ac.uk/~mom22/cacm10.pdf) · [RISC-V RVWMO의 순서 예제](https://docs.riscv.org/reference/isa/v20260120/unpriv/mm-eplan.html)

```mermaid
sequenceDiagram
  participant A as 코어 0
  participant M as 공유 메모리의 관측값
  participant B as 코어 1
  Note over A,B: X=0, Y=0으로 시작
  Note over A: X=1은 코어 0의 쓰기 버퍼에 대기
  Note over B: Y=1은 코어 1의 쓰기 버퍼에 대기
  A->>M: Y 읽기
  M-->>A: r0=0
  B->>M: X 읽기
  M-->>B: r1=0
  A->>M: X=1 반영
  B->>M: Y=1 반영
```

| 모델 | 두 코어의 관측값으로 가능한 결과 |
| --- | --- |
| SC | `(0, 1)`, `(1, 0)`, `(1, 1)` |
| x86-TSO, 위 조건의 배리어 없는 ISA 동작 | 위 세 경우와 `(0, 0)` |

실리콘에서 특정 결과를 100만 번 시험해도 보지 못했다면 그 실행 조건에서 관측되지 않았다고 기록합니다. 금지됐다고 결론 내리려면 대상 모델이나 사양을 확인합니다. 허용 결과를 가능한 하드웨어 결과 목록으로 기록할 때에는 메모리 속성과 명령을 그대로 남깁니다. Linux 커널 코드라면 관련 리트머스와 Linux Kernel Memory Model을 대조할 수 있습니다. [Linux의 리트머스 시험 원문](https://github.com/torvalds/linux/blob/master/tools/memory-model/Documentation/litmus-tests.txt)

## C에서 생산자가 쓴 값을 한 번 공개하기

다음 C11 교육 예제에서는 한 생산자가 `payload`를 한 번 쓰고, 소비자가 준비 상태를 확인한 뒤 읽습니다. 데이터 접근이 두 스레드 사이에서 정렬되는 이유는 소비자의 acquire 읽기가 생산자의 release 저장으로 기록한 `true`를 읽기 때문입니다. 이 조건이 성립하면 앞의 데이터 쓰기가 뒤의 데이터 읽기보다 happens-before 관계에서 앞섭니다. [WG14 N1570 §5.1.2.4, §7.17.3](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf)

```c
#include <stdbool.h>  // 준비 상태의 bool 타입을 사용합니다.
#include <stdatomic.h>  // C11 원자 타입과 메모리 순서 연산을 사용합니다.

static int payload;  // 한 번 공개할 값입니다.
static atomic_bool ready = ATOMIC_VAR_INIT(false);  // 원자 플래그를 false로 초기화합니다.

void publish_once(int value) {  // 생산자 한 곳이 이 함수를 한 번만 호출합니다.
    payload = value;  // 별도의 평범한 정수에 값을 씁니다.
    atomic_store_explicit(&ready, true, memory_order_release);  // 선행 쓰기와 함께 준비 상태를 공개합니다.
}

bool try_read(int *out) {  // 소비자의 유효한 출력 주소를 전달받습니다.
    if (!atomic_load_explicit(&ready, memory_order_acquire)) {  // 아직 준비되지 않았는지 확인합니다.
        return false;  // false를 읽었을 때는 payload에 접근하지 않습니다.
    }
    *out = payload;  // true를 보았다면 공개된 값을 소비자의 공간으로 옮깁니다.
    return true;  // 값이 출력 주소에 기록되었음을 알립니다.
}
```

이 예제에서 `publish_once(42)`가 공개한 `true`를 소비자가 읽으면 결과는 42입니다. 플래그를 `relaxed`로만 읽도록 바꿔도 플래그 자체는 원자적입니다. 하지만 그 변경을 적용한 이 예제에는 평범한 정수인 `payload` 쓰기와 읽기 사이에 필요한 동기화가 없어서 C 데이터 경쟁이 생깁니다. 슬롯을 반복해 쓰려면 소비 완료와 다음 생산자의 소유권 인계도 필요합니다. [C11 멀티스레드의 데이터 경쟁 규칙](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf)

## 결과가 맞는데 느릴 때 · 거짓 공유

인접한 두 카운터를 각기 다른 코어가 갱신해도 두 카운터가 같은 캐시 라인에 놓일 수 있습니다. 일반적인 쓰기 일관성 방식에서 코어가 이 라인의 쓰기 권한을 서로 넘겨받으면 서로 다른 카운터를 갱신하는데도 전송과 대기가 늘 수 있습니다. 이를 거짓 공유(false sharing)라고 합니다. 실제 캐시 라인 크기와 객체 주소를 확인하고, 출력값과 계측 실행을 나누어 비교합니다. [Linux 커널의 False Sharing 안내와 perf c2c](https://docs.kernel.org/next/kernel-hacking/false-sharing.html)

| 확인할 가설 | 비교하는 조건 | 보고할 지표 |
| --- | --- | --- |
| 같은 값에 대한 경쟁 | 하나의 카운터를 모두 갱신하는 경우와 스레드별 카운터를 쓰는 경우 | 값의 일치, 작업 시간과 원자 갱신 비용 |
| 거짓 공유 | 같은 입력과 스레드 배치에서 스레드별 값이 같은 라인에 있을 때와 다른 라인에 있을 때 | 객체 주소 또는 오프셋, 전체 시간, 지원되는 캐시 라인 경합 지표 |
| NUMA나 소켓 간 경로 | 같은 레이아웃에서 스레드와 메모리 배치만 바꿨을 때 | 같은 작업의 지연, 처리량과 배치 정보 |

배치만 바꿨더니 결과값이 달라졌다면 경쟁이나 초기화 같은 기능 문제부터 확인합니다. 결과는 같고 처리량만 달라졌다면 반복 시험에서 편차를 확인한 뒤 캐시 라인 경합 증거와 맞춰 봅니다. 서로 다른 라인에 놓으려는 정렬·패딩은 메모리 사용량을 늘릴 수 있으므로 큰 구조체 배열에서는 전체 성능도 비교합니다.

## English summary

This chapter distinguishes atomicity, coherence, ordering, and ownership. A store-buffering example compares sequential consistency and x86-TSO, and a one-shot C11 example explains when a release/acquire pair publishes ordinary data. A separate checklist addresses false sharing and performance.
