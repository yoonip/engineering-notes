# epoll의 LT·ET 알림과 파이프 읽기 | epoll Level and Edge Readiness

파이프에 `ABC`가 도착했을 때 통지를 받고 `A`만 읽었다고 가정합니다. 남은 `BC`를 두고 다시 대기하면 LT에서는 계속 읽을 수 있다는 통지를 받을 수 있습니다. ET에서는 앞서 받은 통지를 소비했고 새 쓰기나 닫힘이 없으므로, 그대로 다시 기다리면 `BC`가 남아 있는 동안에도 통지가 오지 않을 수 있습니다. 이 글은 익명 파이프 하나에서 그 차이와 마지막 데이터를 읽는 순서를 다룹니다. 읽은 바이트를 레코드로 묶는 방법은 [준비 이벤트와 레코드](준비이벤트와레코드_poll-record-streams.md)에서 이어서 볼 수 있습니다. [Linux `epoll(7)`, Level-triggered and edge-triggered](https://man7.org/linux/man-pages/man7/epoll.7.html)

## 상태와 변화 통지

`epoll`은 커널에 관찰할 파일 디스크립터 목록을 둡니다. `epoll_ctl()`로 어떤 사건을 보고할지 등록하고, `epoll_wait()`로 준비 목록에서 통지를 받습니다. 파일 디스크립터는 열린 입출력 대상을 가리키는 정수 번호입니다. 예제는 파이프의 읽기 끝 하나를 `EPOLLIN`으로 등록합니다.

| 설정 | 통지를 받는 기준 | 일부만 읽고 다시 대기한 경우 |
| --- | --- | --- |
| LT(level-triggered, 기본) | 읽을 수 있는 상태가 이어지는 동안 다시 통지할 수 있습니다. | 버퍼에 `BC`가 남아 있으면 다음 대기 호출도 읽기 준비를 반환합니다. |
| ET(edge-triggered, `EPOLLET`) | 입출력 활동에 따른 준비 사건이 통지를 일으킵니다. | 이미 통지를 받았고 더 들어온 데이터나 상태 변화가 없으면 새 통지가 없을 수 있습니다. 읽기 호출로 남은 데이터를 소비합니다. |

ET의 통지 한 건은 읽을 바이트 수나 쓰기가 발생한 횟수를 알려 주지 않습니다. 대기 사이의 여러 사건이 합쳐져 반환될 수 있고, 새 쓰기나 작성자의 닫힘은 별도 통지를 일으킬 수 있습니다. 따라서 ET의 조건을 단순히 “빈 버퍼가 찰 때 항상 딱 한 번”으로 계산하면 실제 상태를 놓칩니다. [Linux `epoll(7)`, Level-triggered and edge-triggered·Questions and answers](https://man7.org/linux/man-pages/man7/epoll.7.html) · [Linux `epoll_ctl(2)`, EPOLLIN·EPOLLET](https://man7.org/linux/man-pages/man2/epoll_ctl.2.html)

## 읽을 수 있는 데이터, EAGAIN, EOF

블로킹 읽기는 버퍼가 비었을 때 다음 데이터까지 기다립니다. ET에서는 읽기 끝을 비블로킹으로 두고, 통지를 받은 뒤 짧은 조각이 나오더라도 계속 읽습니다. 읽기 결과에 따라 다음 동작을 결정합니다.

| 읽기의 결과 | 이 예에서 뜻하는 것 | 다음 동작 |
| --- | --- | --- |
| 양수 길이의 데이터 | 한 조각을 읽었습니다. 요청 길이보다 짧을 수 있습니다. | 바이트를 처리하고 다시 읽습니다. |
| `EAGAIN` | 지금은 비어 있고 쓰기 끝은 아직 열려 있습니다. | 새 이벤트를 기다립니다. Python `os.read()`에서는 `BlockingIOError`로 처리합니다. |
| 길이 0 | 양수 크기로 읽기를 요청했고, 파이프에 남은 데이터도 쓰기 끝도 없습니다. | EOF를 처리하고 이 스트림의 관측을 끝냅니다. |
| 다른 I/O 오류 | 읽기 오류입니다. | 오류 값을 기록하고 해당 경로의 종료·복구 정책을 따릅니다. |

쓰는 쪽이 남긴 바이트가 있는 동안에도 마지막 쓰기 디스크립터를 닫을 수 있습니다. 이때 `EPOLLIN`과 `EPOLLHUP`이 함께 보고될 수 있습니다. `HUP`만 보고 읽기 끝을 닫으면 아직 읽지 않은 바이트를 잃습니다. 예제에서 `XYZ`를 쓴 뒤 쓰기 끝을 닫으면 2바이트씩 요청한 읽기의 결과는 `XY`, `Z`, 빈 바이트열 순서입니다. 마지막 빈 바이트열을 읽은 시점이 EOF입니다. [Linux `epoll_ctl(2)`, EPOLLHUP](https://man7.org/linux/man-pages/man2/epoll_ctl.2.html) · [Linux `pipe(7)`, I/O on pipes and FIFOs](https://man7.org/linux/man-pages/man7/pipe.7.html) · [Linux `read(2)`, RETURN VALUE·ERRORS](https://man7.org/linux/man-pages/man2/read.2.html) · [Python 3.13 `BlockingIOError`](https://docs.python.org/3.13/library/exceptions.html#BlockingIOError)

```mermaid
flowchart TD
  E["IN 또는 HUP 통지"] --> R["비블로킹으로 읽기"]
  R --> B{"읽은 결과"}
  B -->|"바이트 있음"| C["읽은 바이트 처리"]
  C --> R
  B -->|"EAGAIN"| W["다음 통지 대기"]
  W --> E
  B -->|"길이 0"| F["EOF 처리 및 관측 종료"]
  B -->|"다른 오류"| X["오류 기록과 처리"]
```

## 익명 파이프 실습

[실습 코드](../../../예제_examples/공학기초_foundations/epoll-readiness/epoll_readiness.py)는 같은 프로세스에 익명 파이프를 하나씩 만들고, 한 번의 쓰기와 읽기를 순서대로 진행합니다. Linux 실행 경로는 `select.epoll()`로 실제 커널에 등록합니다. `poll(0, 1)`은 최대 이벤트 한 건을 즉시 조회하므로, 추가 통지가 없는 사례에서도 멈춰 기다리지 않습니다. 모형 경로는 아래 입력에 필요한 통지만 표현하고, 별도로 호스트의 실제 파이프를 열어 읽기 자체를 확인합니다. [Python 3.13 `select.epoll` 객체](https://docs.python.org/3.13/library/select.html#edge-and-level-trigger-polling-epoll-objects) · [Linux `epoll_wait(2)`, DESCRIPTION](https://man7.org/linux/man-pages/man2/epoll_wait.2.html)

| 검사 | 입력과 비교 지점 | 기대값 |
| --- | --- | --- |
| LT 부분 읽기 | `ABC`를 쓰고 첫 통지 뒤 `A`만 읽습니다. | 다음 조회에도 `IN`이 옵니다. `BC`를 읽어 비운 뒤에는 `EAGAIN`입니다. |
| ET 부분 읽기 | 동일하게 한 바이트만 읽고 새 쓰기 없이 즉시 다시 조회합니다. | 두 번째 조회는 비어 있습니다. 대기 없이 직접 읽으면 여전히 `BC`가 나옵니다. |
| ET 비우기 후 재입력 | `ABC`를 모두 읽어 `EAGAIN`을 확인한 뒤 `DE`를 씁니다. | 새 `IN`이 오며 `DE`를 읽고 다시 `EAGAIN`입니다. |
| 닫기와 남은 데이터 | `XYZ`를 쓰고 조회 전에 쓰기 끝을 닫습니다. | `IN`과 `HUP`을 함께 받습니다. `XY`, `Z`를 읽고 EOF가 옵니다. |

아래는 실습 코드에서 통지 뒤 남은 바이트를 읽는 부분입니다. 한 번의 짧은 읽기만으로 다음 통지를 기다렸을 때의 차이를 보여 주기 위해, 부분 읽기 검사에서는 두 번째 조회 전 이 함수를 일부러 호출하지 않습니다. 조회 이후에 대기 없이 함수를 호출해 남은 `BC`를 확인합니다.

```python
def drain(read_chunk, size=2):  # def로 읽기 함수와 한 번의 요청 크기를 받습니다.
    chunks = []  # 리스트에 이 재현에서 성공적으로 읽은 조각을 모읍니다.
    while True:  # 상태를 확인할 때까지 읽기를 반복합니다.
        try:  # 읽기에서 발생할 수 있는 예외를 처리하는 구간입니다.
            chunk = read_chunk(size)  # 양수 크기로 읽어 반환된 바이트열을 받습니다.
        except BlockingIOError:  # 비블로킹 읽기에 지금 줄 데이터가 없는 경우입니다.
            return chunks, "EAGAIN"  # 튜플로 읽은 조각과 종료 이유를 함께 전달합니다.
        if chunk == b"":  # b 접두사는 bytes 리터럴이며, 여기서는 빈 바이트열입니다.
            return chunks, "EOF"  # 남은 데이터까지 읽은 뒤 종료 상태를 전달합니다.
        chunks.append(chunk)  # 읽은 조각을 리스트 끝에 추가한 뒤 계속 읽습니다.
```

실습 파일의 디렉터리에서 실행합니다. Linux 기본 모드는 실제 `epoll`을 사용합니다. Windows에서 `--model`로 실제 익명 파이프 검사까지 실행하려면 파이프에 대한 `os.set_blocking()`이 지원되는 Python 3.12 이상이 필요합니다. [Python 3.13 `os.set_blocking`, Windows 지원 변경](https://docs.python.org/3.13/library/os.html#os.set_blocking)

```bash
python3 -B epoll_readiness.py  # Linux의 epoll에서 네 통지 시나리오를 검사합니다.
python3 -B epoll_readiness.py --model  # 상태 모형과 호스트 익명 파이프 검사를 실행합니다.
```

Windows Python 3.13.14에서 기본·최적화 모드로 `--model`을 실행했고 두 모드의 결과가 같았습니다. 모형의 ET에서는 두 번째 조회가 비었어도 직접 읽기로 `BC`를 확인했습니다. Windows의 실제 파이프 검사에서는 `os.read()`의 결과를 직접 확인했습니다. 빈 파이프에서 열린 쓰기 끝을 유지했을 때 `EAGAIN`을 확인했고, `XYZ`를 쓴 뒤 끝을 닫았을 때 `XY`, `Z`, EOF가 차례로 나왔습니다. 이 실행 환경에는 WSL Linux 배포판이 없어 실제 Linux `epoll` 경로는 실행하지 않았습니다.

```text
Readiness backend: synthetic
LT partial/readiness: (('IN',), b'A', ('IN',), ([b'BC'], 'EAGAIN'), ())
ET partial/readiness: (('IN',), b'A', (), ([b'BC'], 'EAGAIN'), ())
ET close with unread bytes: (('IN', 'HUP'), ([b'XY', b'Z'], 'EOF'))
OS pipe only, without readiness wait: (([], 'EAGAIN'), ([b'XY', b'Z'], 'EOF'))
PASS: 4 modeled readiness cases + 1 real OS pipe case
```

여러 디스크립터를 다루는 시스템에서 한 처리기가 무한히 새 데이터를 받아 계속 읽으면 다른 작업이 늦어집니다. 한 번에 읽는 양을 제한할 때는 아직 비우지 않은 디스크립터를 프로그램 쪽 준비 목록에 두고 다음 순서에서 계속 처리합니다. 이 문서의 실습은 파이프 한 개와 고정된 입력만 사용합니다. [Linux `epoll(7)`, Starvation](https://man7.org/linux/man-pages/man7/epoll.7.html)

## English

Level-triggered epoll can report a pipe again while its read end remains ready. Edge-triggered epoll can leave unread bytes behind without another notification after a partial read. A nonblocking handler drains the data until it reaches EAGAIN, EOF, or an error. A hangup and readability can be reported together, so buffered bytes are processed before EOF. This lab includes a Linux epoll path and a separately verified Windows run with a readiness model and a real anonymous pipe.
