# Linux 실제 시스템 호출 검증 | 2026-12-26

GitHub-hosted Ubuntu 24.04 x86-64, Linux 7.0.0-1020-azure, rustc/Cargo 1.100.1, libc 0.2.171. 최초 실행 후 Region 자체도 스레드 간 이동을 제한하도록 수정하고 전체 검사를 재실행했습니다.

| 검증 | 결과 |
|---|---|
| Debug 통합 테스트 | 7/7 PASS |
| Release 통합 테스트 | 7/7 PASS |
| Debug compile-fail doctest | 2/2 PASS |
| Release compile-fail doctest | 2/2 PASS |
| Clippy -D warnings | PASS |
| 실제 memfd/mmap 프로그램 | PASS |
| 실제 eventfd/epoll 프로그램 | PASS |

```text
MEMFD_SHARED_MAPPING_PASS bytes=11
EVENTFD_EPOLL_BATCH_PASS completions=3
```

두 생산자가 생성한 완료 128개의 순서 없는 ID 집합을 대조했습니다. 이는 실행한 스레드 시험이며 모든 스케줄의 증명은 아닙니다. 파일 매핑의 동일 프로세스 내 순차 접근 및 FD 종료 뒤의 수명을 실제 OS에서 확인했습니다. 실제 DMA, UIO/VFIO, 물리 인터럽트는 사용하지 않았습니다.

## 소스 및 lock SHA-256

```text
32cf4e4b6a583120580ea868e63336bf391da6fb5855159dad0c8a6b4a59cbb1  Cargo.toml
9f2b91bc3c4257dcc57225ed32074dff2648117507fd28521b814bcd143b8a2f  Cargo.lock
9cfc70c47c8c2834186300257cc1d51efe7e94a117b22228830c6b6883c2436a  src/lib.rs
bc10114ace74456d25d4e5c40a3612c2062e646e5fab72102a33fad0a922a6d3  src/main.rs
3552ac8744f9fd76a5cdc5074a36a9a12907460d4913b39bb1fcd8c59c111de4  src/notification.rs
7a310f9b9a7b57bc5a5998142f6b49377aed2f390fe50052fd9eebce26d9aec8  src/shared.rs
d6d346577be23902c414bfc664fb941fc1c44e444a4ddbd1d817e72d9b1c1962  tests/linux_io.rs
```

검증 로그에서 Cargo.lock을 추출했으며 모든 7개 파일을 SHA-256으로 대조했습니다. 공개한 소스와 lock은 이 최종 실행의 입력과 일치합니다.
