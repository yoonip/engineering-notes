# 캐시 라인과 거짓 공유 | Cache Lines and False Sharing

[고성능 병렬 계산](../README.md) · [메모리 계층과 주소](../../../PostSilicon검증_post-silicon-validation/기초와실무_core/03-메모리계층과주소_memory-systems.md)

스레드 수를 늘렸는데 처리량이 오히려 줄 수 있습니다. 각 스레드가 독립적인 통계 카운터만 갱신하는 코드에서도 이런 일이 생깁니다. 값은 따로 있어도 같은 캐시 라인에 놓이면 코어들이 쓰기 권한을 주고받을 수 있습니다. 이 글은 C++에서 계산과 갱신 횟수는 동일하게 유지하고, 두 객체의 배치만 바꿔 시간을 비교합니다. [Linux 커널 문서, False Sharing](https://docs.kernel.org/kernel-hacking/false-sharing.html) · [Intel 최적화 참고서 Vol. 1, §11.4.5](https://cdrdv2-public.intel.com/821612/248966-Optimization-Reference-Manual-V1-050.pdf#page=379)

## 바이트 주소와 캐시 라인

캐시 라인은 CPU가 캐시에 데이터를 저장하고 일관성을 맞추는 단위입니다. 예를 들어 라인이 64바이트이고 8바이트 카운터의 주소가 각각 `0x1000`과 `0x1008`이면 두 카운터는 `0x1000–0x103f`에 속합니다. 다른 코어가 이 라인을 갖고 있다면 한 코어가 쓰기를 시작하면서 상대가 갖고 있던 복사본을 무효화하거나 현행 데이터를 전달해야 할 수 있습니다. 상대 코어가 다시 쓰면 비슷한 조정이 반복됩니다. 실제 데이터 경로는 프로세서와 캐시 배치에 따라 달라집니다. 매번 DRAM까지 접근한다고 가정할 필요는 없습니다.

```mermaid
flowchart LR
    A["코어 A · 카운터 A 갱신"] --> X["같은 라인 · A와 B 포함"]
    B["코어 B · 카운터 B 갱신"] --> X
    C["코어 A · 카운터 A 갱신"] --> Y["라인 A"]
    D["코어 B · 카운터 B 갱신"] --> Z["라인 B"]
```

| 상황 | 예 | 우선 볼 해결 방향 |
| --- | --- | --- |
| 같은 데이터를 실제로 공유 | 두 코어가 같은 전역 카운터를 더합니다. | 공유 자체가 필요하면 정확한 동기화를 유지합니다. 요청을 나누거나 로컬에서 모은 뒤 합칠 수 있는지 확인합니다. |
| 거짓 공유 | 코어별 카운터지만 같은 라인에 인접해 있습니다. | 실제 주소가 같은 라인에 놓이는지 확인하고 자주 갱신하는 데이터를 분리합니다. |
| 같은 라인의 읽기와 쓰기 간섭 | 하나의 스레드가 갱신하는 통계 옆에 다른 스레드가 계속 조회하는 상태가 놓입니다. | 조회한 필드가 갱신 필드와 인접한지 확인하고, 갱신 빈도를 줄이거나 위치를 분리합니다. |
| 같은 라인을 읽기만 함 | 여러 스레드가 초기화 이후 바뀌지 않는 설정을 읽습니다. | 수정에 따른 무효화는 없지만, 캐시 용량과 대역폭은 여전히 확인할 수 있습니다. |

## C++로 같은 계산, 다른 배치 비교

[실습 코드](../../../예제_examples/공학기초_foundations/false-sharing/false_sharing.cpp)는 두 스레드가 각자의 64비트 원자 카운터에 200만 번씩 1을 더합니다. 두 실험 모두 같은 반복문과 시작 신호를 씁니다. 첫 실험은 카운터 두 개를 64바이트 경계에서 시작하는 구조체 하나에 둡니다. 두 번째는 카운터 하나마다 64바이트 정렬을 적용한 구조체를 배열로 배치합니다. 프로그램은 주소를 64로 나눈 몫으로 두 객체가 같은 블록에 속하는지, 실제 원자 연산이 내부 잠금 없이 제공되는지 시작 때 확인합니다. C++의 `alignas`는 객체의 시작 정렬을 지정합니다. 인접한 배열 원소의 정렬까지 맞추려면 원소 형식에 정렬을 적용해야 합니다. [C++ 표준 초안, dcl.align](https://eel.is/c++draft/dcl.align)

```cpp
struct alignas(line_bytes) Slot {        // alignas는 이 형식의 객체를 지정한 경계에 맞춥니다.
    Counter value{0};                   // 중괄호는 원자 카운터의 초깃값을 0으로 둡니다.
};                                      // 구조체 정의를 닫습니다.
counter->fetch_add(1, std::memory_order_relaxed);  // ->로 포인터가 가리키는 카운터에 원자적으로 1을 더합니다.
```

`relaxed`는 다른 메모리 접근의 실행 순서를 동기화하는 용도로 쓰지 않습니다. 카운터 하나의 읽기·수정·쓰기는 여전히 원자적이고, 캐시 라인 배치의 영향도 남습니다. 시작 신호는 별도로 release/acquire를 사용합니다. 제품 코드에서 여러 필드를 함께 전달하는 규칙을 이 예의 카운터와 같은 방식으로 바꾸면 정확성 조건이 달라집니다. [C++ 표준 초안, atomics.order](https://eel.is/c++draft/atomics.order)

저장소 루트에서 다음 명령을 실행합니다. 아래는 Linux 셸에서 쓰는 명령입니다. Windows의 MSYS2 컴파일러로 확인할 때는 출력 이름에 `.exe`를 붙였습니다.

```bash
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic -Werror -pthread 예제_examples/공학기초_foundations/false-sharing/false_sharing.cpp -o false_sharing  # -O2로 최적화하고 스레드 라이브러리와 연결합니다.
./false_sharing  # 같은 라인과 다른 라인 배치를 번갈아 실행합니다.
```

### 로컬 실행 결과

Windows x86-64, Intel Core i7-13700K, MSYS2 GCC 16.2.0에서 실행했습니다. Windows가 보고한 L1 데이터 캐시 라인 크기는 64바이트였습니다. 시작 준비가 끝난 시점부터 두 스레드가 종료할 때까지의 시간을 7회씩 재고, 어느 배치를 먼저 실행하는지 라운드마다 바꿨습니다. [Microsoft CACHE_DESCRIPTOR의 LineSize 필드](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-cache_descriptor)

| 배치 | 관측 범위 | 중앙값 | 실행별 카운터 최종값 |
| --- | ---: | ---: | --- |
| 같은 64바이트 블록 | 25.856–30.369 ms | 29.301 ms | 두 카운터 모두 2,000,000 |
| 서로 다른 64바이트 블록 | 6.872–7.323 ms | 6.944 ms | 두 카운터 모두 2,000,000 |

시간에는 시작 신호 전달과 스레드 종료 대기도 들어갑니다. 스레드를 코어에 고정하거나 캐시 일관성 이벤트를 계수하지 않았습니다. 이 표는 해당 호스트에서 배치를 바꿨을 때 관측한 시간입니다. 코어 조합, 운영체제의 스케줄링과 주파수에 따라 시간 차이가 달라질 수 있습니다. 별도 시험용 사본에서 분리 구조체의 정렬을 의도적으로 없애자, 이 호스트에서는 두 객체가 같은 블록에 들어가 배치 검사가 실행을 중단했습니다.

## 제품 코드에서 재확인할 순서

1. 실제로 느린 구간을 찾아 스레드가 읽고 쓰는 필드와 자료구조를 찾습니다. 주소와 캐시 라인 크기를 함께 기록합니다.
2. 같은 입력과 갱신 횟수로 구조체 배치만 바꿉니다. 스레드 수, 코어 배치, 준비 실행, 측정 구간을 일정하게 두고 처리량과 지연 분포를 확인합니다.
3. 지원하는 Linux 시스템에서는 `perf c2c`가 어느 라인과 호출 위치에서 코어 간 데이터 교환이 관측되는지 좁히는 데 도움이 됩니다. CPU와 커널이 제공하는 이벤트를 먼저 확인합니다. [Linux 커널 문서, perf c2c와 레이아웃 대조](https://docs.kernel.org/kernel-hacking/false-sharing.html)
4. 구조체가 커지면 같은 메모리에 들어가는 항목 수가 줄어듭니다. 많이 갱신하는 필드만 분리하거나, 먼저 스레드별로 모은 뒤 합치는 방식과 비교합니다. 결과를 바로 공유해야 하는지에 따라 선택이 달라집니다.

## English

Independent counters can contend when their writes target the same cache line. The C++ example changes the memory layout while keeping the atomic operations and exact totals fixed. A local measurement illustrates the effect alongside alignment checks and a deliberately collapsed layout. Confirm hardware and scheduling conditions before drawing performance conclusions for a product.
