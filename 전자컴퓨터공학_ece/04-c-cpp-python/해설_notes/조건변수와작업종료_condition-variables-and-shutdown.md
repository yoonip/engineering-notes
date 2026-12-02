# 조건변수로 기다리고 작업 큐 닫기 | Condition Variables and Work Queue Shutdown

센서에서 읽은 정수가 큐에 들어오면 작업 스레드가 하나씩 꺼내 처리한다고 가정합니다. 큐가 비었을 때는 새 작업을 기다립니다. 그런데 프로그램을 종료하려는 순간 비어 있다면 그 스레드도 깨어나야 합니다. 큐에 작업이 남아 있으면 새 입력만 막고, 앞서 받아 둔 작업은 끝까지 꺼낼 수 있어야 합니다.

[고정 크기 링 버퍼](고정크기링버퍼_bounded-ring-buffer.md)에서는 단일 실행 흐름에서 FIFO(먼저 들어온 값을 먼저 꺼내는 순서)를 구현합니다. 여기서는 여러 C++ 스레드가 같은 큐와 종료 상태를 함께 볼 때의 규칙을 다룹니다. 락을 소유하는 객체의 수명은 [C++ 자원 소유권과 RAII](자원소유권과RAII_resource-ownership-and-raii.md)와 연결됩니다.

## 통지를 받으면 조건을 확인합니다

조건변수(condition variable)는 스레드를 기다리게 하거나 깨울 때 사용합니다. 이 큐에서 실제로 판단할 상태는 `items_`와 `closed_`입니다. 두 값에 대한 읽기와 쓰기는 같은 `std::mutex`로 보호합니다. 조건식(predicate)은 그 상태를 읽어 기다릴지 판단하는 함수입니다.

`wait(lock, predicate)`는 처음에 락을 가진 채 조건을 확인합니다. 조건이 거짓이면 락 해제와 대기 진입을 하나의 동작으로 수행해서, 생산자나 종료 담당자가 같은 락을 얻어 상태를 바꿀 수 있게 합니다. 대기에서 깨어나면 락을 다시 얻은 뒤 조건을 확인합니다. `wait`에 조건을 전달한 형태는 조건이 거짓일 동안 다시 기다리는 반복문과 같습니다. [C++ 작업 초안 `[thread.condition.condvar]` §§7–14](https://eel.is/c++draft/thread.condition.condvar) · [`[thread.condition.general]` §§2–4](https://eel.is/c++draft/thread.condition.general)

| 일어난 일 | 조건을 다시 보는 이유 |
| --- | --- |
| 소비자가 시작하기 전에 생산자가 값을 넣고 통지했습니다. | 시작한 소비자가 락을 잡으면 이미 값이 들어 있습니다. 조건이 처음부터 참이어서 직전 통지를 기다리지 않습니다. |
| 상태 변화 없이 통지가 오거나 대기가 이유 없이 풀렸습니다. | 큐가 비었고 열려 있다면 여전히 대기가 필요합니다. 이유 없이 대기가 풀리는 경우를 허위 깨움(spurious wakeup)이라고 부릅니다. |
| 깨어난 소비자보다 다른 소비자가 먼저 뮤텍스를 잡고 값을 꺼냈습니다. | 깨어났을 때와 락을 다시 얻었을 때 큐의 상태가 다를 수 있습니다. 최종 판단은 락을 다시 얻은 뒤의 상태로 합니다. |

통지는 대기 중인 스레드에게 상태 변경 가능성을 알려 줍니다. 앞서 도착한 통지가 나중에 사용할 신호로 저장된다고 가정하면 먼저 도착한 작업을 놓칠 수 있습니다. 통지하는 쪽도 상태를 같은 뮤텍스로 바꿉니다. 뮤텍스를 풀면 같은 뮤텍스를 다음에 획득하는 동작과 동기화됩니다. [C++ Core Guidelines CP.42](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rconc-wait) · [C++ 작업 초안 `[thread.mutex.requirements.mutex]`](https://eel.is/c++draft/thread.mutex.requirements.mutex)

## 비었을 때와 닫혔을 때

용량 제한이 있는 큐에는 기다리는 쪽이 둘 있습니다. 소비자는 새 작업을, 생산자는 빈 칸을 기다립니다. 실습은 각 대기에 조건변수 하나를 둡니다. 생산자와 소비자의 조건은 아래와 같습니다.

| 함수 | 대기를 끝낼 조건 | 이후 동작 |
| --- | --- | --- |
| `push(value)` | `closed_ \|\| items_.size() < capacity_` | 닫혔으면 `false`를 반환합니다. 열려 있으면 작업을 넣고 소비자를 깨웁니다. |
| `pop()` | `closed_ \|\| !items_.empty()` | 값이 있으면 가장 앞의 값을 반환하고 생산자를 깨웁니다. 큐가 닫혔고 비었을 때 `std::nullopt`로 끝을 알립니다. |
| `close()` | 같은 뮤텍스 안에서 `closed_ = true`를 설정합니다. | 소비자와 생산자 양쪽에 `notify_all()`을 호출합니다. 이미 들어간 데이터는 큐에 남습니다. |

`close()`가 꽉 찬 큐에서 실행되면 빈 칸을 기다리던 생산자도 깨어납니다. 이때 새 값은 추가하지 않습니다. `push()`와 `close()`가 동시에 호출될 때는 뮤텍스로 보호한 실제 처리 순서를 기준으로 판정합니다. `push()`가 먼저 값을 넣었다면 그 값은 정상적으로 소비됩니다. `close()`가 먼저 상태를 바꿨다면 이후 `push()`는 거부됩니다.

```mermaid
flowchart TD
  R["pop에서 뮤텍스 획득"] --> Q{"큐에 값이 있거나 닫혔는가"}
  Q -->|"아니요"| W["락을 놓고 대기"]
  W --> A["깨어나 락을 다시 획득"]
  A --> Q
  Q -->|"예"| E{"큐에 값이 있는가"}
  E -->|"예"| P["맨 앞 항목 반환 및 생산자에 통지"]
  E -->|"아니요"| Z["닫히고 비었으므로 nullopt 반환"]
```

아래 코드는 소비자가 상태를 확인한 뒤 맨 앞 항목을 가져오는 부분입니다. 락을 가진 동안 항목을 얻고 큐에서 제거합니다. 실제 센서 데이터의 변환이나 저장은 반환받은 작업을 처리하는 쪽에서 진행합니다.

```cpp
std::unique_lock<std::mutex> lock(mutex_);                    // 대기 중에 해제와 재획득이 가능한 락을 만듭니다.
can_pop_.wait(lock, [this] { return closed_ || !items_.empty(); }); // 람다로 종료 또는 데이터 도착을 확인합니다.
if (items_.empty()) {                                       // 대기 조건이 참인데 비어 있다면 종료 상태입니다.
    return std::nullopt;                                     // optional에 반환할 정수가 없음을 알립니다.
}                                                             // 종료 분기를 닫습니다.
const int value = items_.front();                            // front로 FIFO의 첫 값을 복사합니다.
items_.pop_front();                                          // 값을 가져왔으므로 큐의 한 칸을 비웁니다.
lock.unlock();                                               // 상태 기록을 끝내고 락을 놓습니다.
can_push_.notify_one();                                      // 빈 칸을 기다리는 생산자 한 명을 깨웁니다.
return value;                                                // optional 안에 꺼낸 값을 담아 반환합니다.
```

종료 절차에서는 `close()`를 호출하고, 각 작업 스레드가 작업을 마친 뒤 종료한 것까지 확인합니다. 여러 작업자가 큐에서 항목을 꺼냈다면, 한 작업자가 `nullopt`를 받는 시점에 다른 작업자는 이미 꺼낸 값을 처리 중일 수 있습니다. `std::thread`를 사용하면 모든 작업 스레드를 `join()`한 뒤 큐와 조건변수의 수명을 끝냅니다. 실습은 `std::async`로 시작한 작업의 결과를 `future.get()`으로 받습니다. [C++ 작업 초안 `[thread.condition.condvar]`의 소멸자 계약](https://eel.is/c++draft/thread.condition.condvar) · [`[thread.thread.member]`, join](https://eel.is/c++draft/thread.thread.member) · [`[futures.async]`](https://eel.is/c++draft/futures.async)

## 대기와 종료를 재현하는 C++17 실습

[실습 코드](../../../예제_examples/공학기초_foundations/condition-variable-queue/condition_queue.cpp)에서 차례에 맞게 실행하도록 하는 데는 시간 지연을 쓰지 않습니다. 작업 스레드는 큐의 뮤텍스를 쥔 상태에서 대기 조건이 거짓임을 `std::promise`로 알려 줍니다. 시험을 지휘하는 스레드는 그 알림을 받은 뒤 같은 큐에 `close()`나 `pop()`을 호출합니다. 뮤텍스를 얻기 위해서는 대기자가 이를 놓아야 하므로, 큐 상태가 확인되는 순서를 만들 수 있습니다. 3초 제한은 진행하지 않는 시험에서 실패를 보고하기 위한 장치입니다.

| 시나리오 | 독립 기대값 |
| --- | --- |
| 소비자 생성 전에 `7` 저장 | 첫 소비자가 바로 `7`을 얻습니다. |
| 빈 큐에서 소비자 둘이 대기 | 닫으면 둘 다 깨어나서 EOF를 받습니다. |
| `10`, `20`을 넣고 닫기 | 더 넣을 수 없고, `10` → `20` → EOF 순으로 읽습니다. 다시 닫아도 같은 상태입니다. |
| 한 칸 큐의 값 `31`, 기다리는 생산자의 새 값 `32` | `31`을 꺼내면 생산자가 빈 칸을 얻습니다. 다음 값은 `32`입니다. |
| 한 칸 큐의 값 `41`, 기다리는 생산자의 새 값 `42` | 닫으면 `42` 입력은 거부됩니다. 이미 저장한 `41`을 읽고 EOF를 확인합니다. |
| 빈 열린 큐에 상태를 바꾸지 않고 통지 | 소비자는 조건을 다시 검사합니다. 실제로 큐를 닫은 뒤 EOF가 나옵니다. |

실습은 정수의 FIFO를 `std::deque`로 구현하며 용량 한도는 저장할 항목 수입니다. 컨테이너가 메모리를 추가 할당할 수 있습니다. 삽입이 예외로 실패하면 아직 남은 빈자리를 기다리는 생산자가 다시 확인할 수 있게 알린 뒤 예외를 호출자에게 전달합니다. 메모리 할당 실패 자체는 이 실행의 검사 항목에 포함되지 않습니다. [C++ 작업 초안 `[deque.modifiers]` §3](https://eel.is/c++draft/deque.modifiers)

실습 디렉터리에서 빌드하고 실행합니다. GCC의 `-pthread` 옵션은 스레드 지원을 쓰기 위한 빌드 옵션입니다. Windows에서는 출력 이름에 `.exe`를 사용할 수 있습니다. [GCC Link Options의 `-pthread`](https://gcc.gnu.org/onlinedocs/gcc/Link-Options.html)

```bash
g++ -std=c++17 -pthread -Wall -Wextra -Wpedantic -Werror condition_queue.cpp -o condition_queue  # C++17로 스레드 실습을 빌드합니다.
./condition_queue  # 종료와 FIFO 순서가 기대값에 맞는지 검사합니다.
```

Windows MSYS2의 GCC 16.2.0에서 기본 C++17 빌드와 `-O2 -DNDEBUG` 빌드를 각각 20회 실행했습니다. 모든 실행에서 6개 사례가 기대값과 일치했습니다. 종료 때 생산자 통지를 빼면 생산자 대기 시험이 시간 초과했고, 닫힌 큐에서 곧바로 EOF를 반환하도록 바꾸면 첫 작업이 사라졌다는 판정이 나왔습니다. 실제 시스템의 스레드 응답 한도는 별도의 계측이 필요합니다. 아래는 정상 빌드의 실행 기록입니다.

```text
PASS item pushed before consumer starts
PASS close empty queue wakes both waiting consumers
PASS close preserves FIFO jobs, then returns EOF
PASS pop frees space for a blocked producer
PASS close full queue rejects waiting producer and drains old job
PASS notification alone does not satisfy the predicate
PASS 6/6 queue cases
```

## English

A condition variable prompts a worker to recheck shared state under its mutex. The bounded queue waits for either available work or closure on the consumer side and for either space or closure on the producer side. Closing rejects subsequent submissions, wakes both groups of waiters, and preserves previously queued work until consumed. Workers should finish before the queue is destroyed. The C++17 lab tests early notification, an unchanged predicate after waking, FIFO draining, and shutdown with waiting producers or consumers.
