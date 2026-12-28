# 29. MMU 심화: Sv39 page walk, superpage, PTE 권한, memory attribute

[목차](README.md) · [08장 주소 변환](08-memory-ordering-and-dma.md) · [실행 모델](sv39_walk_model.mjs) · [검증 JSON](sv39_walk_result.json)

## 1. ISA가 정의하는 주소 변환과 구현

가상 주소는 software가 사용하고, translation은 physical address와 접근 permission 및 attributes를 결정한다. TLB는 translation result를 cache한다. Page table entry 형식은 architecture가 정의하는 부분이지만 cache 크기, page-walk unit과 최적화는 implementation-specific이다.

| Architecture | 대표 translation regime | Root/config |
|---|---|---|
| A64 | stage-1, 지원되는 경우 stage-2 | TTBR/TCR/MAIR; stage-2 별도 |
| Armv7-A | short/long descriptor (지원 조건) | TTBR, TTBCR, 관련 controls |
| Cortex-M7 | MPU region, 일반적 VA→PA page walk 없음 | MPU region config |
| x86-64 | multi-level paging | CR3, CR0/CR4/EFER 등 |
| RISC-V | Bare/Sv39/Sv48 등 구현 선택 | satp.MODE/ASID/PPN |

CPU MMU가 DMA master의 주소를 모두 변환하는 것은 아니다. Device DMA address, IOMMU, interconnect mapping을 따로 검증한다.

## 2. Sv39 주소 필드와 PTE

Sv39는 3개 VPN index(9 bits each)와 12-bit offset으로 구성한다. RV64 VA bits 63:39는 bit38과 일치해야 하는 canonical form이다. Page table의 각 PTE는 8 bytes. 다음 그림은 baseline PTE를 bit 0에서 63 방향으로 표시했다.

![PTE layout](figures/50-sv39-pte.svg)

| Field | 의미 |
|---|---|
| V | valid |
| R/W/X | read/write/execute permission |
| U | user page |
| G | global mapping semantics |
| A/D | accessed/dirty 상태 |
| RSW | supervisor software 사용 field |
| PPN | physical page number |
| high bits | baseline에서는 reserved, optional extension이 의미를 정의할 수 있음 |

R=0,W=1은 invalid 조합이다. R=1 또는 X=1인 valid entry는 leaf 후보. Nonleaf에서는 해당 사양의 reserved field 제약과 다음-level table PPN을 확인한다. A/D 관리 방식은 선택된 extension과 architecture revision에 따라 달라진다. 본 모델은 Svade-style fault-on-clear를 택했다. 자동 A/D update, PMP, physical bus fault detail, PBMT/NAPOT 등은 모델링하지 않는다. 실제 OS page table을 읽거나 수정하지 않는 in-process synthetic table이다.

## 3. Page size와 superpage

![Superpages](figures/51-sv39-superpages.svg)

| Leaf level | Page size | Page offset | Alignment |
|---:|---:|---|---|
| 2 | 1 GiB | VA[29:0] | leaf PPN 하위 18 bits zero |
| 1 | 2 MiB | VA[20:0] | leaf PPN 하위 9 bits zero |
| 0 | 4 KiB | VA[11:0] | normal page |

가상 VA=0x12345ABC. 4 KiB leaf PA base=0x80001000이면 PA=0x80001ABC. 2 MiB leaf PA base=0x80200000이라면 offset=0x145ABC → PA=0x80345ABC. 1 GiB leaf base=0x80000000이면 offset=0x12345ABC → PA=0x92345ABC. 이 값은 synthetic mapping이며 실제 physical addresses가 아니다.

## 4. 권한, SUM 및 MXR

| 조건 | 모델에서의 판정 |
|---|---|
| U-mode, U=0 page | denied |
| S-mode, U=1 page, SUM=0 | denied |
| S-mode, U=1 page, execute | denied regardless of SUM |
| Read, R=0/X=1, MXR=1 | permission 조건에서 read 허용 가능 |
| Write, W=0 | denied |
| A=0 | selected Svade-style model faults |
| Write, D=0 | selected Svade-style model faults |

Page access permission과 physical memory protection은 서로 다른 층이다. 이 모델은 translation permission만 확인하며 실제 CPU/OS 보호 구조의 전체 동작을 재현하지 않는다.

## 5. 직접 실행한 모델

![Walk decision path](figures/52-sv39-model.svg)

[sv39_walk_model.mjs](sv39_walk_model.mjs)는 BigInt로 64-bit VA/PTE를 다루고 Map으로 가상 PTE storage를 표현한다. 각 level에서 valid, leaf/nonleaf, reserved, permission, alignment를 확인하고 physical address를 조합한다. 없는 synthetic PTE를 access-fault로 분류하는 것은 이 모델의 단순한 환경 규칙이다.

| 시험 | 실행 결과 |
|---|---:|
| permission matrix (256 low-bit patterns × 2 modes × 3 access types × 2 SUM × 2 MXR) | 6144 |
| leaf and explicit fault examples | 9 |
| 합계 | 6153 PASS |

- VA 0x12345abc, level 0 → PA 0x80001abc
- VA 0x12345abc, level 1 → PA 0x80345abc
- VA 0x12345abc, level 2 → PA 0x92345abc
- VA 0xffffffc000000fff, level 0 → PA 0x90000fff

독립 expected permission set으로 결과를 비교했고, negative canonical VA, 4 KiB/2 MiB/1 GiB leaf, invalid nonleaf, reserved high bit, superpage alignment 및 missing table을 확인했다. 256 flags는 low flags 부분의 전체 pattern이며 PTE 64-bit 전체 공간을 exhaustive하게 검증한 것이 아니다.

~~~bash
node sv39_walk_model.mjs
~~~

이번 JS 실행 환경에서 동일 model functions를 실제 실행했다. 별도 Node process 및 hardware walker는 미실행이다.

## 6. TLB, ASID 및 invalidation

~~~mermaid
flowchart LR
 A["VA + address space context"] --> T["TLB lookup"]
 T -->|"hit"| P["PA + cached permissions"]
 T -->|"miss"| W["Page-table walk"]
 W --> F["Fill translation"]
 F --> P
 W -->|"fault"| E["Exception / OS handler"]
~~~

ASID/PCID는 translation을 address space와 연관시키는 데 사용된다. Mapping 변경 뒤 cache에 오래된 translation이 남을 수 있으므로 OS가 architecture-specific synchronization 및 remote shootdown을 적용한다. RISC-V SFENCE.VMA의 local scope와 global mapping semantics, A64 TLBI 및 필요한 barriers, x86 invalidation mechanism은 서로 동일한 명령이 아니다. 실제 system register 변경이나 page table 조작 실습은 제공하지 않는다.

## 7. ARM memory attributes와 DMA 연결

A64 PTE AttrIndx는 MAIR_ELn의 attribute field를 참조한다. Normal memory와 Device memory는 cacheability, ordering, speculation 및 access semantics에 영향을 준다. Shareability와 permission, access size를 별개로 관리한다. Armv7-A에는 다른 translation attributes를 사용한다. Cortex-M7은 MPU 및 cache configuration과 SoC memory map을 확인한다. Device register에 normal cacheable mapping을 사용해도 된다고 가정하지 않는다. OS/driver의 documented mapping과 DMA API를 사용한다.

공식 참고: [RISC-V Supervisor ISA v1.13](https://docs.riscv.org/reference/isa/priv/supervisor.html) · [Arm A-profile reference](https://developer.arm.com/documentation/ddi0487/latest) · [Linux DMA API](https://docs.kernel.org/core-api/dma-api-howto.html).
