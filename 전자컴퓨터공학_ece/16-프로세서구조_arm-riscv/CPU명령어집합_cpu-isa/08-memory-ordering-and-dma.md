# 08. 주소 변환·메모리 순서·DMA 심화

[목차](README.md) · [이전](07-registers-abi-exceptions.md) · [다음](09-fp-vector-and-validation.md)

## 1. CPU가 보는 주소와 장치가 보는 주소

| 주소 종류 | 예 | 설명 |
|---|---|---|
| Virtual address (VA) | 사용자 포인터 | CPU translation 전 |
| Physical address (PA) | 메모리 frame 또는 MMIO region | CPU/SoC 물리 주소 공간 |
| Bus/DMA address | device-visible mapping | DMA API/IOMMU/bridge에 의해 결정 |
| MMIO address | 장치 register 접근 | 특정 memory attributes와 ordering 필요 |
| File offset | ELF의 byte 위치 | runtime VA/PA와 직접 동일하지 않음 |

하나의 포인터를 uintptr_t로 변환했다고 DMA address가 얻어지는 것이 아니다. Linux에서는 DMA mapping API가 반환한 주소와 CPU virtual mapping을 각각 사용한다.

## 2. MMU 주소 변환 예제: Sv39

![Sv39 page walk](figures/07-sv39.svg)

Sv39에서는 가상 주소의 하위 39비트가 translation에 사용되고 63:39는 bit38을 sign-extend한 형태여야 한다. 4 KiB page와 3단계 table 예에서 VPN[2:0] 각각 9 bits, page offset 12 bits다. PTE는 8 bytes이므로 한 4 KiB table에 512개 PTE를 담는다.

가상 주소 0x0000000012345ABC를 가정한다.

| 항목 | 식 | 값 |
|---|---|---|
| offset | VA & 0xFFF | 0xABC |
| VPN[0] | (VA>>12)&0x1FF | 0x145 |
| VPN[1] | (VA>>21)&0x1FF | 0x91 |
| VPN[2] | (VA>>30)&0x1FF | 0x0 |

각 level에서 table base+index×8의 PTE를 읽는다. valid 및 permission, leaf/non-leaf, reserved bits, accessed/dirty 상태와 지원 기능을 검토한다. 예를 들어 leaf가 physical base 0x80001000을 지정하면 4 KiB page의 PA는 0x80001ABC이다. 이는 교육용 mapping이다.

| PTE 속성(대표) | 의미 |
|---|---|
| V | validity |
| R/W/X | read/write/execute permission |
| U | user accessibility |
| G | global mapping 조건 |
| A/D | accessed/dirty 및 관련 관리 규칙 |
| PPN | physical page number |

RISC-V에서는 상위 level에서 leaf를 만날 수 있으며 superpage alignment가 요구된다. 실제 사양의 fault 조건 및 A/D 처리 옵션을 확인한다. Arm stage-1 page walk와 x86-64 paging은 구조가 비슷해 보이지만 PTE 형식과 permission bit 의미가 같지 않다.

### 주소 변환 시험의 경계

- 같은 VA를 다른 PA에 매핑하기 전/후의 값.
- page offset 0, last byte, next page.
- read-only, execute-never 등 정의된 permission 조합.
- TLB invalidate/shootdown 전후: 반드시 OS/architecture 규칙을 지킨 시험.
- ASID/PCID context switch 및 stale translation 분리.

Page fault는 translation 실패를 관측한 결과일 수 있으며, CPU core의 결함을 직접 의미하지 않는다.

## 3. Coherence vs ordering vs atomicity

| 질문 | 해당 개념 |
|---|---|
| 같은 cache line의 최신 값은 어떻게 다른 코어에 전달되는가? | coherence |
| X에 쓰고 Y에 쓸 때 다른 코어가 어느 순서로 볼 수 있는가? | consistency/ordering |
| 하나의 increment 중간에 다른 core가 끼어들 수 있는가? | atomicity |
| device가 DRAM에 새 값이 있다는 것을 언제 볼 수 있는가? | visibility + DMA coherency |
| store instruction이 retire되면 실제 peripheral 동작도 끝났는가? | completion protocol; 반드시 그렇지는 않음 |

coherence protocol(MESI 계열 등)은 특정 구현의 상태·message를 통해 일관성을 관리한다. ISA의 memory model은 관측이 허용되는 순서의 계약이다. MESI를 사용한다고 sequential consistency가 자동으로 성립하지 않는다.

## 4. Store buffering과 message passing

SB 시험의 초기 x=y=0. 두 thread가 각자의 변수에 store한 후 상대 변수를 load한다. SC에서는 두 load가 모두 0을 읽는 순서를 구성할 수 없다. 그러나 일부 일반 memory model은 store→load 관측 완화로 이를 허용한다. 실제 결과를 비교하려면 atomic/assembly harness, memory type, ordering semantics와 형식 모델을 확정해야 한다.

![release-acquire 메시지 전달](figures/13-memory-order.svg)

~~~c
#include <stdatomic.h>
#include <stdint.h>
static uint32_t payload;
static _Atomic unsigned ready;

void producer(void) {
    payload = 42;
    atomic_store_explicit(&ready, 1, memory_order_release);
}
int consumer(uint32_t *result) {
    if (atomic_load_explicit(&ready, memory_order_acquire) != 1)
        return 0;
    *result = payload;
    return 1;
}
~~~

한 번만 publish하는 예시이다. consumer가 release 또는 적합한 release sequence의 값을 acquire로 읽은 경우 앞선 payload write와 후속 read 사이의 happens-before가 성립한다. 반복 사용이나 여러 producer를 추가하면 별도 ownership/lifetime 규칙을 설계해야 한다.

| C11 ordering | 대표 목적 |
|---|---|
| relaxed | atomicity와 modification order, 다른 일반 메모리 ordering은 제한적 |
| acquire | 적절한 release와 동기화하여 후속 접근을 보장 |
| release | 적절한 acquire에 선행 접근을 게시 |
| acq_rel | RMW에서 acquire와 release |
| seq_cst | SC atomic operations의 단일 total order 등 추가 제약 |

atomic 변수에 대해서만 원자성을 얻는 것과 주변 non-atomic data race를 없애는 것은 다른 문제다. raw volatile 변수를 멀티스레드 테스트에 사용하지 않는다.

## 5. Barrier를 구분하기

| 도구 | 해결하는 문제 | 해결하지 않는 것 |
|---|---|---|
| compiler barrier | compiler 이동 제한 | CPU ordering 자체, DMA cache maintenance |
| CPU memory barrier | architecture scope의 ordering | 모든 cache flush, device task completion |
| instruction synchronization | 변경된 실행 context/instruction visibility | 일반 DMA ownership |
| cache clean/invalidate | 해당 cache maintenance | 프로그램의 thread synchronization 전체 |
| atomic RMW | 특정 객체의 indivisible update | 모든 장치에 대한 동시성 보장 |
| device readback/completion | 장치별 완료 조건 | 일반 memory model 전체 |

Arm DMB/DSB/ISB의 scope, domain, access type을 구별한다. RISC-V FENCE의 predecessor/successor 집합(I/O/R/W), FENCE.I의 local instruction fetch 동기화와 SMP publication 규칙을 구별한다. x86에서 일반 WB 메모리의 release/acquire가 MOV로 매핑되는 이유는 compiler ordering과 해당 CPU memory model이 함께 충족되기 때문이다. 모든 MMIO에 적용되는 규칙은 아니다.

## 6. DMA와 cache coherency

![CPU와 DMA 데이터 경로](figures/09-dma.svg)

예: CPU가 descriptor와 payload를 준비하고 DMA 장치에 전달한다. CPU와 DMA의 데이터 경로가 완전히 coherent한지 SoC와 OS의 DMA API에서 확인한다. Noncoherent path에서는 CPU가 dirty cache line에 쓴 값이 장치에서 아직 보이지 않거나, 장치가 변경한 DRAM 값이 CPU stale cache line 때문에 읽히지 않을 수 있다.

~~~mermaid
sequenceDiagram
  participant C as CPU / driver
  participant M as DMA mapping API
  participant D as Device
  C->>C: Prepare payload and descriptor
  C->>M: Map / sync and transfer ownership
  C->>D: Notify via documented doorbell
  D->>D: Read/write buffer
  D-->>C: Completion status / IRQ
  C->>M: Sync / return ownership
  C->>C: Check signature and guard bytes
~~~

Coherent allocation도 descriptor의 field update ordering까지 자동 해결하는 것은 아니다. Linux driver에서는 dma_alloc_coherent, dma_map_single, dma_sync_single_for_cpu/device, dma_wmb 등 각 API의 계약·direction·ownership을 확인한다. 장치 문서에 맞는 writel/readl 및 completion protocol을 사용한다. 위 sequence는 특정 SoC의 실제 register command가 아니다.

## 7. AX7015B, STM32, Raspberry Pi 적용

| 플랫폼 | 중요한 CPU/시스템 구분 | 검증 방향 |
|---|---|---|
| Zynq-7000 Cortex-A9 | MMU/cache, PS-PL interconnect, HP/ACP 등 포트 계약 | CPU-only baseline → documented DMA path |
| Cortex-M7 STM32 | MPU/cache와 MCU bus matrix, SRAM bank | buffer placement, driver cache rules, IRQ |
| Raspberry Pi 4 Cortex-A72 | Linux VA/PA, OS mapping, multicore ordering | user-space atomics → supported driver tests |
| x86-64 host | WB vs MMIO, IOMMU, PCIe | host results와 device results 분리 |

실제 board-specific addresses, clock/reset, DMA capabilities는 revision 및 공식 TRM에 따르며 일반 ISA 문서로 대체하지 않는다.

## 8. 실패를 구분하는 진단 표

| 실패 패턴 | 우선 확인 | 다음 분리 |
|---|---|---|
| CPU read/write만 실패 | address, type, alignment | CPU-only memory signature |
| DMA에서만 데이터가 오래됨 | ownership, cache, direction | documented sync 전후 |
| 특정 page boundary에서 fault | mapping 및 access size | PTE/OS fault log |
| multicore에서만 오류 | C race, atomicity, ordering | single-thread, formal allowed set |
| 장치 completion timeout | doorbell, interrupt, DMA mapping | documented status/driver logs |
| store 후 status 미변화 | posted write, device processing | documented completion condition |

실제 실리콘 오류 여부를 판단하기 전에 test precondition, compiler output, reference expectation, first failure를 저장한다. [공식 Linux memory barriers](https://docs.kernel.org/core-api/wrappers/memory-barriers.html) · [DMA API HOWTO](https://docs.kernel.org/core-api/dma-api-howto.html) · [RISC-V RVWMO](https://docs.riscv.org/reference/isa/unpriv/rvwmo.html)
