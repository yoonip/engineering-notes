# 30. 실제 Linux 페이지 권한과 fault 관측 실습

[목차](README.md) · [C 소스](host_vm_lab.c) · [실제 로그](host_vm_result.txt) · [29장 MMU 모델](29-sv39-page-walk-and-memory-attributes.md)

## 1. 목표

Page permission은 ISA의 translation 및 access protection과 OS의 메모리 관리 정책이 만나는 지점이다. 앞 장에서는 synthetic Sv39 PTE를 해석했다. 이번에는 x86-64 Linux 프로세스가 자신이 할당한 anonymous memory의 접근 권한을 OS API로 변경하고, 정상 접근과 기대되는 접근 거부를 직접 확인한다.

이 실습은 타 프로세스, 실제 page table, kernel address, device 또는 privileged register를 직접 읽거나 변경하지 않는다. 테스트 데이터는 현재 프로세스에서 할당한 두 page에만 존재한다. 보호 조건을 우회하는 것이 아니라 정상적으로 적용되는지 검사한다.

![Page permissions](figures/54-native-page-permissions.svg)

| 단계 | page 0 | page 1 | 기대 동작 |
|---|---|---|---|
| 초기 mmap | R/W | R/W | 양쪽 시작/끝 byte read/write |
| mprotect 첫 page | R | R/W | page 0 read 성공, write denied |
| mprotect 둘째 page | R | NONE | page 1 read/write denied |
| restore | R/W | R/W | 다시 쓰기/읽기 성공 |
| munmap | 해제 | 해제 | OS mapping 해제 성공 |

PROT_READ와 PROT_NONE의 실제 hardware encoding을 직접 확인한 것이 아니라 Linux의 API-level 결과를 측정했다. OS와 ISA마다 PTE layout이 다르다. Page size 역시 runtime에서 sysconf(_SC_PAGESIZE)로 조회한다. 관측값은 4096 bytes이다.

## 2. negative test를 격리하는 이유

![Isolated negative test](figures/55-isolated-page-fault.svg)

고의적인 access-denied instruction이 일반 main process를 종료시키면 뒤의 시험을 진행할 수 없다. 이 예제는 fork한 child에서 기대되는 읽기/쓰기를 수행하고, SIGSEGV handler가 signal code를 확인해 지정된 exit code로 종료한다. Parent는 waitpid로 그 결과를 비교한다. Handler에서 printf 같은 일반 비동기 signal-safe가 아닌 작업을 하지 않고 _exit만 사용한다.

| Linux user-space evidence | 의미 |
|---|---|
| SIGSEGV + SEGV_ACCERR | 매핑의 권한 위반에 대응하는 signal code |
| SIGSEGV + SEGV_MAPERR | 매핑되지 않은 주소에 대한 별도 code |
| ESR_EL1 / CR2 / xcause | CPU architecture별 별도 privileged evidence |
| child exit status | harness가 signal/si_code를 변환한 기록 |

이 시험에서는 첫 번째 유형을 확인했다. SIGSEGV만 보고 ARM의 ESR이나 RISC-V의 cause 값을 추정하면 안 된다. Signal routing 및 code는 OS가 정의하고 제공하는 interface이다. C language 자체가 임의 invalid pointer 접근에 대해 SIGSEGV를 보장하는 것은 아니다. 이 예제는 Linux mmap/mprotect, volatile byte access, POSIX signal/wait 동작을 전제로 하는 제한된 시스템 검증이다.

## 3. 실제 결과

~~~text
PASS RW boundaries: page_size=4096
PASS read-only read
PASS read-only write: SIGSEGV/SEGV_ACCERR in child
PASS PROT_NONE read: SIGSEGV/SEGV_ACCERR in child
PASS PROT_NONE write: SIGSEGV/SEGV_ACCERR in child
PASS restored RW
PASS unmap
~~~

7개 그룹 PASS. Native x86-64 Linux, GCC 14.2.0, -O2, UBSan. Parent와 child의 signal 및 접근 결과를 비교했으며 kernel page table raw fields, real TLB entries, privileged exception registers는 미확인이다. 실물 Arm/RISC-V hardware에서는 미실행이다.

## 4. 재현

~~~bash
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined host_vm_lab.c -o host_vm_lab
./host_vm_lab
~~~

Linux/WSL과 fork/mmap/mprotect가 지원되는 환경에서만 실행한다. Runtime이 해당 API를 제한하는 환경에서는 BLOCKED/FAIL 원인을 기록한다. Memory permission을 완화하는 시스템 전역 설정은 변경하지 않는다.

## 5. Post-Silicon 검증으로 확장

| 요구사항 | 추가 실험 설계 | 증거 |
|---|---|---|
| read-only page | 정상 read 및 거부되는 write | process signal + architecture status(승인된 환경) |
| no-access mapping | read/write 각각 negative test | exact access, OS fault |
| page boundary | last/first byte 정상 access | address, size, canary |
| permission change | OS API 적용 전후 정상 동작 | mapping lifecycle |
| context switch | 각각 독립 process mapping | own process result |
| executable mappings | 별도 승인된 test image 및 정책 | NOT RUN |
| MMU/PMP/MPU | platform-specific architecture suite | NOT RUN |

이 실습은 CPU의 access protection에 대한 end-to-end user-space 관측이다. 권한 fault 처리의 root cause를 더 깊게 확인하려면 architecture syndrome, OS handler와 actual mapping을 함께 봐야 한다.

참고: [mprotect(2)](https://man7.org/linux/man-pages/man2/mprotect.2.html) · [sigaction(2)](https://man7.org/linux/man-pages/man2/sigaction.2.html) · [RISC-V supervisor ISA](https://docs.riscv.org/reference/isa/priv/supervisor.html).
