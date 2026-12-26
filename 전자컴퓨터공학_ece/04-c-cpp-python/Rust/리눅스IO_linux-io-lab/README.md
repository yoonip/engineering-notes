# Rust Linux 공유 메모리 및 완료 알림 검증

[전체 Rust 학습](../README.md) · [실행 기록](VALIDATION.md) · [공유 메모리 코드](src/shared.rs) · [완료 알림 코드](src/notification.rs) · [통합 테스트](tests/linux_io.rs)

## 1. 실무 문제

호스트 검증 프로그램은 데이터가 들어오는 메모리와 작업 완료를 알리는 이벤트를 서로 구별해야 합니다. 파일 디스크립터와 메모리 매핑의 수명, 완료 큐의 순서, 알림 병합, timeout, 과도한 요청의 거절이 정확해야 정상/실패 판정도 신뢰할 수 있습니다. 이 프로젝트는 Linux의 실제 memfd_create, ftruncate, mmap, munmap, eventfd, epoll_create1, epoll_ctl, epoll_wait, read, write를 Rust libc 경계에서 호출합니다. 하드웨어 대신 인프로세스의 가상 완료 생산자를 사용합니다.

```mermaid
flowchart LR
    A[memfd_create] --> B[ftruncate]
    B --> C[MAP_SHARED mapping A]
    B --> D[MAP_SHARED mapping B]
    C --> E[Sequential shared bytes]
    D --> E
    P[Completion producer threads] --> Q[Mutex-protected FIFO]
    Q --> N[eventfd kernel counter]
    N --> R[epoll readiness]
    R --> S[Single receiver]
    Q --> S
```

두 매핑의 데이터 확인과 스레드 간 완료 알림은 별개 실험입니다. 공유 매핑을 다른 스레드의 가상 장치와 동시에 사용하는 구현이 아닙니다.

## 2. 실제 OS API와 Rust의 경계

| API | 역할 | 코드에서 확인할 내용 |
|---|---|---|
| memfd_create(MFD_CLOEXEC) | RAM에 backed된 익명 파일 | OwnedFd로 소유권을 인수 |
| ftruncate | 파일의 논리적 크기를 설정 | 최대 1MiB, 0 크기 거절 |
| mmap(MAP_SHARED) | 같은 파일의 가상 주소 매핑 | MAP_FAILED 검사, offset+length checked_add |
| munmap | 매핑 해제 | Mapping의 Drop에서 한 번 수행 |
| eventfd | 커널의 64비트 이벤트 카운터 | 8바이트 쓰기/읽기, EAGAIN/EINTR 처리 |
| epoll_wait | 등록 FD의 readiness 대기 | 남은 시간으로 EINTR 이후 재대기 |
| Mutex<VecDeque> | 실제 완료 데이터 보존 | 큐 용량, 순서, 알림 개수 일치 검사 |

FD는 정수라는 표현과 달리 실제 커널 자원입니다. OwnedFd는 소유된 디스크립터의 닫기를 처리하며, 성공한 mmap의 수명은 FD를 닫는 시점과 독립적입니다. Mapping의 Drop에서 범위를 해제합니다. 두 매핑을 동시에 다른 스레드에서 수정하지 못하도록 Region과 Mapping 모두 !Send, !Sync로 제한했습니다. volatile 사용은 접근을 보존하기 위한 것이지 원자적 동시 접근을 보장하는 수단이 아닙니다.

## 3. 공유 메모리 실습

- 예제 1: 같은 memfd의 두 MAP_SHARED 매핑에서 초기 0, 첫 매핑의 쓰기, 두 번째 매핑의 읽기를 확인합니다. 반대 방향 수정도 확인합니다.
- 예제 2: memfd 소유자를 drop한 뒤 남아 있는 매핑을 읽어 수명이 유지되는지 확인합니다.
- 예제 3: 마지막 한 바이트, 길이 0, 범위 초과, usize 덧셈 overflow를 구분합니다.
- 예제 4: Region과 Mapping을 각각 thread::spawn으로 이동하는 코드가 컴파일되지 않는지 확인합니다.

이 도구는 내부 memfd를 외부로 반환하지 않고 크기를 다시 변경하지 않습니다. 같은 프로세스의 비신뢰 코드 또는 외부 프로세스가 이 파일을 임의로 접근/변경하지 않는다는 전제입니다. 보안 sandbox는 아닙니다. mmap이 성공했다고 DMA에 적합한 물리 연속 버퍼가 된다는 뜻도 아닙니다.

## 4. 완료 큐와 eventfd/epoll

기본 eventfd는 EFD_SEMAPHORE를 사용하지 않을 경우 여러 번 기록된 값을 합산하고 읽을 때 카운터를 0으로 되돌립니다. 따라서 이벤트 한 번과 디스크립터 하나가 반드시 일대일로 도착하지 않습니다. 큐 항목은 generation, serial, bytes를 갖고 이벤트 카운터는 대기 알림의 역할을 맡습니다. 이벤트 카운터 자체를 완료 ID로 사용하지 않습니다.

```text
send:
    lock queue
    check capacity
    push completion
    write eventfd (+1)
    on error: pop_back
    unlock

receive:
    epoll_wait (bounded wait)
    lock queue
    read eventfd counter
    require counter == queue.len()
    drain the queue
    unlock
```

큐 삽입과 eventfd 기록을 같은 Mutex 아래에 둡니다. 삽입이 실패하거나 가득 찬 경우 알림을 보내지 않습니다. 수신 측도 같은 잠금으로 카운터와 큐를 읽으므로 이 제한된 single-consumer 모델에서 불일치나 중복 소비를 찾을 수 있습니다. 알림 오류 후 안전한 재시작 정책은 별도로 설계해야 합니다. 대기 예산은 epoll 대기 시간이며 잠금 획득까지 포함하는 엄격한 end-to-end deadline은 아닙니다. 종료된 모든 송신자의 통지나 shutdown protocol도 구현하지 않았습니다.

## 5. 실제 검증 예제

| 검사 | 기대 결과 |
|---|---|
| 4개 완료를 연속 보내고 epoll 대기 | 한 batch에서 4개 완료 순서 일치 |
| 작업 스레드가 완료 1개 발행 | 실제 eventfd readiness 관측 |
| 빈 큐 timeout | None, 성공 완료가 아님 |
| capacity 1에 두 번째 완료 | WouldBlock, 불필요한 알림 없음 |
| 두 생산자가 각각 64개 완료 | 128개 ID를 누락·중복 없이 회수 |
| thread-bound 매핑의 이동 | 컴파일 단계 거절 |

동시성 실행은 실제 Linux 스레드 및 커널 API를 사용하지만 모든 스케줄을 열거한 모델 검사는 아닙니다. 앞선 [Loom 검증](../동시성검증_loom/README.md)과 목적을 구분합니다.

## 6. 실행 및 재현

Linux x86-64에서 실행합니다. 최초 실행 시 고정한 libc 의존성 다운로드가 필요합니다.

```bash
cargo test --locked
cargo test --locked --release
cargo clippy --locked --all-targets -- -D warnings
cargo run --locked --release --quiet
```

관측한 출력:

```text
MEMFD_SHARED_MAPPING_PASS bytes=11
EVENTFD_EPOLL_BATCH_PASS completions=3
```

## 7. 실제 장치 적용 전 필요한 지식

실제 UIO/VFIO/PCIe 장치에서는 MMIO 접근 폭, IRQ/MSI-X 설정, interrupt acknowledge 및 mask, DMA map/unmap, IOMMU, descriptor/doorbell ordering, reset quiesce, buffer pinning 등의 별도 계약이 필요합니다. 여기서 eventfd 알림은 실제 MSI/IRQ를 발생시키지 않습니다. 커널 모듈이나 실제 장치 파일을 사용하지 않았습니다.

## 참고 자료

- [memfd_create(2)](https://man7.org/linux/man-pages/man2/memfd_create.2.html)
- [mmap(2)](https://man7.org/linux/man-pages/man2/mmap.2.html)
- [eventfd(2)](https://man7.org/linux/man-pages/man2/eventfd.2.html)
- [epoll_wait(2)](https://man7.org/linux/man-pages/man2/epoll_wait.2.html)
- [Linux DMA mapping guide](https://docs.kernel.org/core-api/dma-api-howto.html)

## English

This lab exercises actual Linux memfd/mmap, eventfd and epoll calls through Rust's libc interface. A bounded completion FIFO is kept consistent with kernel notification counts. The memory-mapping wrappers are restricted to one thread, and compile-fail tests check that restriction. It is a native user-space OS experiment with simulated completions, not a DMA driver, device interrupt test, or physical silicon validation.
