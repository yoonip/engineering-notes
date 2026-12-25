# 05. Linux Kernel — 리눅스 커널 구조

> 독립 개념 학습 문서 | Post-Silicon Validation. 아래 예시는 원리 설명을 위한 가상 사례이며 실물 측정 결과가 아닙니다.

## 1. 정의와 필요한 이유

커널은 하드웨어 자원을 관리하고 프로세스·메모리·파일·네트워크·장치에 대한 추상화를 제공한다. 사용자 공간은 시스템 호출을 통해 커널 서비스에 접근한다.

## 2. 구조와 흐름

```text
User process → System call → Kernel subsystem → Driver → Hardware
```

- scheduler는 runnable task 중 실행 대상을 결정한다. process/thread의 실행 문맥과 virtual address space, kernel stack을 구분한다.
- 메모리 관리는 page table, page allocator, virtual memory area, page fault 및 page cache로 연결된다. VFS는 파일시스템과 장치 파일의 공통 인터페이스를 제공한다.
- IRQ context와 process context는 제약이 다르다. sleeping 가능한 함수, lock 순서, atomic context 규칙을 지켜야 한다. 커널 Oops/panic은 user-space 오류와 다르다.

## 3. 이해를 돕는 사례

1. read()가 장치 파일을 대상으로 하면 VFS를 통해 file_operations와 드라이버로 이어질 수 있다. 일반 파일 read 경로와 같지 않을 수 있다.
2. 프로세스가 page fault를 일으켜도 정상적인 demand paging이면 커널이 매핑을 만들어 재개한다. 모든 fault가 결함은 아니다.
3. 드라이버에서 NULL pointer dereference가 발생하면 커널 call trace로 최초 오류 지점을 추적한다. 이후 연쇄 오류와 구분한다.

## 4. 실무 검증에서 놓치지 말아야 할 것

- 커널 버전·config·module·DTB·command line·최초 로그를 고정해 비교한다. 부팅 성공은 전체 드라이버 검증 통과가 아니다.
- 작업이 sleep 가능한 문맥인지와 lock 의존성을 분석한다.

## 5. 스스로 설명하기

**질문:** user mode와 kernel mode를 나누는 이유는?

**답:** 권한과 자원 접근을 격리해 한 프로그램의 오류가 시스템 전체를 직접 손상시키는 것을 제한하고, 통제된 시스템 호출을 제공하기 위해서다.

## 6. 관련 개념과 참고 자료

[06-linux-device-driver](06-linux-device-driver.md) · [07-device-tree](07-device-tree.md) · [09-mmu-iommu](09-mmu-iommu.md) · [54-kernel-testing](54-kernel-testing.md)

- [Linux kernel documentation](https://docs.kernel.org/)
- [Linux core APIs](https://docs.kernel.org/core-api/index.html)

[전체 개념 목차](README.md)
