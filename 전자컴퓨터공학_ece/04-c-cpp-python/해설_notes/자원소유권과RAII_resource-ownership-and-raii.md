# C++ 자원 소유권과 RAII | C++ Resource Ownership and RAII

함수가 파일을 열고 입력을 검사한다고 가정합니다. 입력이 잘못됐을 때 중간에서 반환하고, 작업 도중 예외를 던지고, 모든 처리를 마쳐 정상 반환하는 경우가 있습니다. 각 분기에서 닫기를 반복하면 일부 경로에서 놓치기 쉽습니다. RAII(Resource Acquisition Is Initialization)는 자원 획득과 객체 초기화를 연결하고, 그 객체가 소멸할 때 자원을 정리하도록 설계하는 방법입니다.

## 범위를 나갈 때 일어나는 일

| 경로 | 소유 객체에 일어나는 일 |
| --- | --- |
| 블록 끝 또는 조기 `return` | 생성이 끝난 자동 저장 기간의 지역 객체가 블록을 빠져나가면서 소멸합니다. |
| 예외가 처리기로 전달됨 | 예외 처리기까지 돌아가는 과정에서 필요한 지역 객체를 생성 완료의 역순으로 소멸시킵니다. 이 과정을 스택 풀기(stack unwinding)라고 합니다. |
| 생성자 본문에서 실패 | 바깥 객체의 생성은 완료되지 않습니다. 이미 생성이 끝난 멤버는 소멸하므로, 먼저 얻은 자원을 멤버에 맡기면 뒤 단계의 실패에서도 정리할 수 있습니다. |
| 프로세스 강제 종료 또는 전원 상실 | 일반적인 스코프 종료와 다른 사건입니다. 프로세스 안의 소멸 시점에 의존하는 저장·종료 절차에는 별도의 복구 방침이 필요합니다. |

장치를 열어 외부 핸들을 얻은 다음 예외 가능 작업을 하기 전에 소유 객체에 넘깁니다. 예시의 `FailsAfterAcquisition`은 `Channel` 멤버가 만들어진 뒤 예외를 던지며, 외부에서 해당 자원의 닫힘을 확인합니다. [C++ 작업 초안 `[stmt.dcl]` §2](https://eel.is/c++draft/stmt.dcl) · [`[except.ctor]` §§1–3](https://eel.is/c++draft/except.ctor) · [`[support.start.term]`](https://eel.is/c++draft/support.start.term)

```mermaid
flowchart LR
  A["자원 획득과 소유 객체 초기화"] --> B["필요한 작업과 짧은 참조 대여"]
  B --> C["정상 종료 또는 조기 반환"]
  B --> D["예외가 처리기로 전달됨"]
  C --> E["살아 있는 소유 객체 소멸"]
  D --> E
  E --> F["자원 정리"]
```

## 소유권과 빌려 쓰는 참조

| 표현 | 해제 책임 | 사용 시 확인할 것 |
| --- | --- | --- |
| `std::unique_ptr<T, D>` | 한 객체가 자원을 소유합니다. 값이 남아 있으면 소멸할 때 지정한 해제 함수 `D`를 적용합니다. | 복사가 금지됩니다. 이동으로 소유권을 넘깁니다. |
| `const T&` 또는 빌려 쓰기로 약속한 `const T*` | 호출자의 자원을 잠시 사용합니다. | 참조는 소유권을 넘기지 않습니다. 포인터는 비어 있을 수 있고, 사용 중에는 소유 객체가 자원을 계속 유지해야 합니다. |
| 값으로 보관하는 `std::ofstream` 또는 `std::vector<T>` | 표준 라이브러리 객체가 내부 자원을 관리합니다. | 바깥 클래스는 중복된 해제 코드를 만들 필요 없이 각 멤버의 복사·이동·소멸 규칙을 따를 수 있습니다. |

`std::move(owner)`는 `owner`를 이동 연산에 넘길 수 있도록 참조 유형을 바꿉니다. 실제 이전은 이동 생성자나 이동 대입이 수행합니다. 예제의 `Channel`은 `unique_ptr` 멤버 하나로 소유 상태를 보관합니다. 이 멤버를 이동하면 목적지가 자원을 소유하고 출발지는 비게 됩니다. 목적지에 이미 자원이 있으면 이동 대입 중에 이전 자원을 정리합니다. `get()`으로 얻은 포인터는 읽을 때 사용하고 닫기 책임은 소유자에게 있습니다. [C++ 작업 초안 `[forward]`](https://eel.is/c++draft/forward) · [`[unique.ptr.single.ctor]`](https://eel.is/c++draft/unique.ptr.single.ctor) · [`[unique.ptr.single.asgn]`](https://eel.is/c++draft/unique.ptr.single.asgn) · [`[unique.ptr.single.dtor]`](https://eel.is/c++draft/unique.ptr.single.dtor)

## 표준 멤버로 소유권 표현하기

Rule of Zero는 자원 관리 멤버가 이미 필요한 특수 멤버 함수의 동작을 제공할 때, 바깥 클래스가 복사·이동·소멸 코드를 다시 정의하지 않는 설계입니다. 일반 생성자나 업무 함수는 필요에 따라 작성합니다. `Channel`은 기존 장치를 본뜬 슬롯을 사용자 지정 해제 함수가 있는 `std::unique_ptr`로 감쌉니다. 객체의 복사 금지와 이동은 이 멤버의 규칙에서 따라옵니다. 파일 출력이라면 용도에 맞는 `std::ofstream`을 값으로 보관하는 방식도 있습니다. [C++ Core Guidelines C.20](https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines#Rc-zero)

아래는 이미 파일을 연 출력 클래스의 일부입니다. 쓰기·비우기·닫기 오류를 호출자가 처리할 필요가 있다면, 성공을 돌려주기 전에 상태를 확인합니다. `ofstream::close()`는 파일 버퍼를 닫는 데 실패하면 `failbit`를 설정합니다. 스트림의 예외 마스크에 따라 예외가 나올 수 있으므로 호출 경로의 오류 처리 방식과 맞춥니다. 파일 버퍼의 소멸자는 정리를 시도하며 그 과정의 예외는 전파하지 않습니다. [C++ 작업 초안 `[ofstream.members]` §5](https://eel.is/c++draft/ofstream.members) · [`[filebuf.cons]`, 소멸자](https://eel.is/c++draft/filebuf.cons)

```cpp
struct CaptureFile {                                      // struct로 파일 스트림을 포함하는 자료형을 정의합니다.
    std::ofstream output;                                 // 값 멤버가 열린 파일과 내부 버퍼를 관리합니다.
    [[nodiscard]] bool finish() {                         // 결과를 확인할 수 있는 오류 보고 경로를 제공합니다.
        output.flush();                                    // 스트림에 대기하는 출력을 밀어냅니다.
        const bool flushed = static_cast<bool>(output);    // 스트림 상태를 bool 값으로 읽습니다.
        output.close();                                    // 닫기 자체에서도 파일 버퍼 오류가 나올 수 있습니다.
        return flushed && static_cast<bool>(output);       // 두 상태가 모두 성공일 때 true를 돌려줍니다.
    }                                                      // finish 함수의 범위를 닫습니다.
};                                                         // 중괄호와 세미콜론으로 자료형 정의를 마칩니다.
```

`finish()`는 열린 출력 스트림에 사용합니다. 버퍼를 비우고 파일을 닫았다는 성공값은 전원 차단 후까지 저장 내용의 보존을 증명하지 않습니다. 영속성이 요구되면 대상 운영체제와 저장장치의 동기화 계약을 확인합니다. Linux에서는 닫기가 실패한 파일 디스크립터를 그대로 다시 닫으면 이미 다른 파일에 배정된 번호를 닫을 수 있으므로, 오류 뒤 자원을 다시 사용할 수 있는지 시스템 문서를 먼저 읽습니다. [Linux `close(2)`, Dealing with error returns from close()](https://man7.org/linux/man-pages/man2/close.2.html) · [Linux `fsync(2)`, DESCRIPTION](https://man7.org/linux/man-pages/man2/fsync.2.html)

## 조기 반환, 이동, 종료 실패 실습

[실습 코드](../../../예제_examples/공학기초_foundations/raii-ownership/channel_ownership.cpp)는 교육용 슬롯의 열림 여부·닫기 시도 횟수·닫기 순서를 기록합니다. 슬롯 객체는 실습 함수의 지역 변수이고, `Channel`이 해당 슬롯의 닫기 책임을 맡습니다. 슬롯의 열림과 닫힘은 모형 안에서 기록합니다.

| 입력 | 독립 기대값 |
| --- | --- |
| 정상 범위 종료, 입력 부적합으로 조기 반환 | 두 경우 모두 각각 정확히 한 번 닫힙니다. |
| 순서대로 슬롯 3, 4를 연 뒤 작업 예외 발생 | 슬롯 4는 종료 오류를 보고하도록 구성했습니다. 원래 작업 예외가 처리기에 도달하고 닫기 기록은 4, 3입니다. |
| 멤버 획득 직후 생성자 실패 | 생성 완료한 멤버가 정확히 한 번 닫힙니다. |
| 이동 생성, 이동 대입 | 이동한 객체만 자원을 갖습니다. 대입 시 기존 목적지 슬롯이 먼저 닫히고 새 슬롯은 목적지가 소멸할 때 한 번 닫힙니다. |
| 명시적 닫기 성공·실패 | 실패 상태는 호출자가 확인할 수 있습니다. 이 슬롯은 오류가 나도 열린 상태가 소모되므로, 뒤의 호출과 소멸 과정에서 닫기를 반복하지 않습니다. |

`unique_ptr::release()`는 해제 함수를 부르지 않고 저장하던 포인터를 돌려준 뒤 자신을 비웁니다. 그래서 아래 함수는 포인터를 받은 뒤 슬롯을 닫으며, 그 결과를 전달합니다. 오류 때 호출을 재시도할 수 있는 API라면 언제 소유 상태를 비울지부터 그 API의 계약에 맞게 정해야 합니다. [C++ 작업 초안 `[unique.ptr.single.modifiers]`, release](https://eel.is/c++draft/unique.ptr.single.modifiers)

```cpp
[[nodiscard]] CloseStatus finish() noexcept {                  // 닫기 상태를 반환하며 예외가 빠져나가지 않도록 합니다.
    Slot* current = slot_.release();                            // 포인터를 받아 오고 소유 멤버를 비웁니다.
    return current ? close_slot(*current) : CloseStatus::empty; // 값이 있는 경우에만 역참조하고 자원을 닫습니다.
}                                                               // finish 함수의 범위를 닫습니다.
```

실습 디렉터리에서 다음 명령으로 빌드합니다. 실행 파일 이름은 새 파일을 만들 수 있는 위치에서 사용합니다. Windows에서는 실행 파일 이름에 `.exe`를 붙일 수 있습니다. [GCC C++ 언어 옵션](https://gcc.gnu.org/onlinedocs/gcc/C_002b_002b-Dialect-Options.html) · [GCC 경고 옵션](https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html)

```bash
g++ -std=c++17 -Wall -Wextra -Wpedantic -Werror channel_ownership.cpp -o channel_ownership  # C++17로 빌드하고 경고를 오류로 처리합니다.
./channel_ownership  # 실행 파일을 시작해 여덟 소유권 사례의 결과를 확인합니다.
```

Windows 호스트의 MSYS2 GCC 16.2.0에서 C++17 기본 빌드와 C++20 `-O2 -DNDEBUG` 빌드를 실행했습니다. 양쪽 모두 경고 없이 빌드됐고 8개 사례가 기대값과 일치했습니다. 이동 대신 복사를 시도한 코드에서는 컴파일 오류가 발생했고, 명시적 닫기에서 동일한 슬롯을 두 번 닫도록 바꾼 코드에서는 실패가 보고됐습니다. 별도로 위의 `CaptureFile` 코드를 새 임시 파일에 사용한 뒤 두 바이트가 그대로 저장됐는지 확인했습니다. 종료 오류는 교육용 슬롯에 주입했고 실제 장치나 저장 매체의 오류는 측정하지 않았습니다. 아래는 기본 실행에서 발췌했습니다.

```text
PASS early return
PASS exception unwind preserves primary error and reverse release order
PASS constructor failure releases the initialized member
PASS move assignment releases destination's old lease
PASS explicit failed finish reports error without a second close
PASS 8/8 ownership cases
```

## English

RAII ties cleanup to the lifetime of an owner. A borrowed reference can be used while the resource remains live, and a move transfers ownership without creating a second owner. A standard-library member can supply the needed special member functions under the Rule of Zero. The C++ lab checks normal exit, early return, exception unwinding, construction failure, moves, and explicit close results. Use an explicit finish operation when the caller needs to see an error that destructor cleanup cannot report.
