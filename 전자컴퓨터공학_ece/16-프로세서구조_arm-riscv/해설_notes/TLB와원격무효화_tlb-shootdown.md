# TLB와 원격 무효화 | TLB Invalidation and Shootdown

[프로세서 구조](../README.md) · [English](#english)

운영체제가 같은 가상 페이지를 새 물리 프레임에 연결한 뒤, 여러 코어가 계속 그 주소를 사용한다고 가정합니다. 페이지 테이블을 보면 새 프레임이 등록되어 있지만 다른 코어의 주소 변환기에는 이전 결과가 남아 있을 수 있습니다. 이 글에서는 페이지 테이블 갱신, 로컬 TLB 무효화, 원격 코어의 완료 확인이 각각 무엇을 보장하는지 살펴봅니다.

## 페이지 테이블과 TLB

CPU가 명령에서 사용하는 가상 주소는 가상 페이지 번호와 페이지 안쪽 위치를 나타내는 오프셋으로 나뉩니다. 4 KiB 페이지라면 하위 12비트가 페이지 안쪽 위치입니다. 메모리 관리 장치인 MMU는 페이지 테이블의 항목(PTE, page table entry)을 따라가 물리 프레임을 찾고, 그 프레임에 같은 오프셋을 적용합니다. TLB(translation lookaside buffer)는 가상 페이지에서 물리 프레임으로 가는 변환을 캐시에 보관해 이 탐색을 줄입니다. 모델에 따라 변환과 함께 접근 속성도 저장합니다. [프로세스와 가상 메모리](../../07-컴퓨터공학기초_cs-foundations/해설_notes/같은주소다른메모리_processes-memory-concurrency.md) · [Linux 6.12, Cache and TLB Flushing Under Linux](https://docs.kernel.org/6.12/core-api/cachetlb.html)

| 구분 | 저장 대상 | 이 글의 갱신 사례 |
| --- | --- | --- |
| 페이지 테이블 | 운영체제가 정한 가상 페이지와 물리 프레임의 연결 관계 | `view` 페이지를 `old-frame`에서 `new-frame`으로 옮깁니다. |
| TLB | 이전에 얻은 주소 변환 | 캐시된 `view → old-frame` 연결을 무효화해야 새 변환을 다시 얻을 수 있습니다. |
| 데이터 캐시 | 코드가 읽거나 쓴 데이터의 캐시 라인 | 새 프레임에 들어 있는 데이터와 이전 프레임의 데이터는 별개로 관리됩니다. |

페이지 테이블을 저장한 메모리가 다른 코어에도 일관되게 보이더라도 각 코어의 주소 변환에는 별도의 유지 작업이 필요할 수 있습니다. TLB에 맞는 항목이 없다면 캐시 미스가 나고, 변환기는 테이블에서 다시 찾습니다. 이때 유효한 항목이 있으면 변환을 채워 작업을 이어 갈 수 있습니다. 유효한 매핑이나 요청한 접근에 필요한 권한을 얻지 못하면 페이지 폴트 처리가 필요할 수 있습니다. [Linux 6.12, TLB flush와 캐시 flush의 구분](https://docs.kernel.org/6.12/core-api/cachetlb.html) · [VIPT와 데이터 캐시의 주소 사용](페이지안의캐시인덱스_vipt.md)

## RISC-V에서 어느 변환까지 무효화하는가

RISC-V의 hart는 명령을 독립적으로 실행하는 하드웨어 스레드입니다. OS가 페이지 테이블을 수정한 뒤 실행하는 `SFENCE.VMA`는 실행한 hart에 이미 보이는 수정과 이후의 관련 주소 변환을 순서에 맞게 연결합니다. 주소 변환 하드웨어에 남아 있는 관련 항목도 무효화합니다. 여기서 주소 공간 식별자(ASID, address-space identifier)는 같은 가상 주소를 사용하더라도 어느 주소 공간의 변환인지를 구별하는 태그입니다. RISC-V에서 ASID의 의미는 hart마다 다를 수 있습니다. 전역(global)으로 표시한 매핑은 ASID에 독립적입니다. [RISC-V Privileged Architecture v20250508, §12.2.1](https://docs.riscv.org/reference/isa/v20250508/_attachments/riscv-privileged.pdf#page=137) · [같은 절의 hart별 ASID 설명](https://docs.riscv.org/reference/isa/v20250508/_attachments/riscv-privileged.pdf#page=139)

| `rs1`에 넘긴 가상 주소 | `rs2`에 넘긴 ASID | 보장하는 최소 범위 |
| --- | --- | --- |
| `x0` | `x0` | 모든 주소 공간의 모든 주소 변환을 포함합니다. |
| `x0` | ASID를 담은 레지스터 | 해당 주소 공간이며 전역 매핑은 제외됩니다. |
| 주소를 담은 레지스터 | `x0` | 그 주소에 해당하는 말단 PTE의 변환을 모든 주소 공간에서 대상으로 삼습니다. 전역 매핑을 포함합니다. |
| 주소를 담은 레지스터 | ASID를 담은 레지스터 | 그 주소에 해당하는 말단 PTE의 변환을 지정한 주소 공간에서 대상으로 삼습니다. 전역 매핑은 제외됩니다. |

말단(leaf) PTE는 물리 프레임으로 이어지는 항목입니다. 중간 단계의 PTE는 다음 테이블 위치를 담아서 그 아래 여러 주소에 영향을 줍니다. 규격은 중간 항목을 바꿀 때 `rs1=x0`을 사용하도록 설명합니다. `x0`를 직접 쓰는 것과 다른 레지스터에 숫자 0을 담아 넘기는 것에도 차이가 있습니다. 예를 들어 `rs2`가 후자이면 선택한 주소 공간은 ASID 0이며 전역 매핑을 무효화할 의무는 없습니다. 한편 규격은 구현이 필요한 범위보다 더 많은 변환을 무효화하는 것도 허용합니다. 실습 코드는 범위를 이해하기 위해 표에 적힌 범위만 제거합니다. [RISC-V Privileged Architecture v20250508, §12.2.1의 피연산자 조합과 PTE 수정 사례](https://docs.riscv.org/reference/isa/v20250508/_attachments/riscv-privileged.pdf#page=138)

## 다른 코어까지 갱신을 끝내는 흐름

Hart 0과 hart 1이 처음에 `view → old-frame`을 사용했다고 가정합니다. Hart 0이 페이지 테이블의 새 값을 게시하고 자기 변환을 무효화해도 hart 1의 변환은 그대로 남을 수 있습니다. 여러 hart의 주소 변환을 동기화하는 일을 TLB shootdown, 즉 원격 TLB 무효화라고 부릅니다. RISC-V 규격이 소개하는 한 방법은 페이지 테이블 쓰기를 원격 hart가 관찰할 수 있게 순서를 맞춘 다음, 코어 간 인터럽트로 요청을 보내는 것입니다. 수신 측은 자기 범위에 `SFENCE.VMA`를 수행한 뒤 완료를 돌려줍니다. 인터럽트를 보낸 시각과 작업이 끝났음을 확인하는 시각은 다릅니다. [RISC-V Privileged Architecture v20250508, §12.2.1의 원격 동기화 예](https://docs.riscv.org/reference/isa/v20250508/_attachments/riscv-privileged.pdf#page=137)

```mermaid
flowchart LR
    U["PTE 수정 및 게시"] --> Q["대상 hart에 무효화 요청"]
    U --> L["요청 hart의 로컬 변환 무효화"]
    Q --> R["원격 hart의 로컬 변환 무효화"]
    R --> A["원격 hart가 완료를 돌려줌"]
    L --> C["모든 대상의 완료 확인"]
    A --> C
    C --> F["다른 참조도 해제되면 이전 프레임 반환"]
```

이전 프레임을 재사용하려면 무효화 대상의 완료뿐 아니라 같은 프레임을 가리키는 다른 매핑과 장치가 유지하는 참조의 수명도 맞아야 합니다. 일반적인 데이터 페이지의 회수와 페이지 테이블 자체의 회수는 구분합니다. 구현에 따라 페이지 테이블을 순회 중인 실행 흐름까지 고려할 수 있습니다. Linux의 `mmu_gather`는 해제할 페이지를 모은 다음, 해당 범위의 TLB 무효화와 해제 순서를 관리합니다. CPU가 해당 주소 공간을 실행한 적이 없어 변환을 가지고 있을 가능성이 없다고 판단할 수 있다면 불필요한 요청도 생략할 수 있습니다. [Linux v6.12, `asm-generic/tlb.h`의 `mmu_gather` 계약](https://github.com/torvalds/linux/blob/v6.12/include/asm-generic/tlb.h#L4-L105) · [Linux 6.12, SMP 범위와 `mm_cpumask()`](https://docs.kernel.org/6.12/core-api/cachetlb.html)

## 실무에서 순서와 성능을 따로 확인합니다

1. 운영체제나 하이퍼바이저의 갱신 경로를 추적할 때는 변경한 주소 공간, 가상 주소 범위, 요청을 받은 CPU 집합, 각 완료 통지, 마지막 해제 시점을 한 흐름으로 기록합니다. 로컬에서만 새 매핑이 보이면 대상 집합과 원격 구간을 먼저 대조합니다.
2. 모든 대상이 응답했는데 이전 매핑을 참조한다는 검사 결과가 나오면, 주소·ASID·전역 범위가 변경한 항목을 덮는지 확인합니다. 잠금을 사용하더라도 변환기 갱신과 다른 코어의 관찰 순서가 어떤 계약으로 보장되는지 검토합니다.
3. 내용이 맞고 지연만 길다면, 요청 횟수와 대상 코어 수를 같은 작업량에서 비교합니다. 여러 페이지의 개별 무효화 비용과 넓은 범위를 한 번 비운 뒤 다시 채우는 비용 사이에는 차이가 있습니다. Linux x86 설명의 `trace_tlb_flush()` 추적점과 페이지 테이블 탐색 관련 성능 카운터는 이 비용을 구분하는 단서입니다. 사용 가능한 카운터와 이름은 CPU에 따라 확인합니다. [Linux 6.12, x86 TLB 무효화와 다시 채우는 비용](https://docs.kernel.org/6.12/arch/x86/tlb.html)

이때 장치 DMA가 사용하는 주소 변환은 CPU의 TLB 변환과 별도로 확인합니다. CPU 쪽에서 완료를 받았어도 장치 매핑 제거와 버퍼 수명이 완료되었다는 의미는 아닙니다. [메모리 계층의 CPU MMU와 장치 IOMMU](../../../PostSilicon검증_post-silicon-validation/기초와실무_core/03-메모리계층과주소_memory-systems.md)

## 이름으로만 만든 두 hart 실습

[Python 모델](../../../예제_examples/공학기초_foundations/tlb-shootdown/tlb_shootdown.py)은 `view`, `old-frame`처럼 문자열로 붙인 이름만 다룹니다. `publish_remap`은 변경한 PTE가 이미 모든 hart에 보이는 상태를 표현합니다. 각 hart의 변환 캐시는 사전으로 만들고, 무효화 전까지 이전 항목을 보유하도록 정했습니다. RISC-V 하드웨어가 이 과정에서 매번 이전 변환을 쓴다는 뜻은 아닙니다. 규격은 관련 무효화 이전에 적용할 수 있는 새 변환과 이전 변환의 범위를 별도로 정의합니다. 실습에는 실제 메모리 접근 순서나 인터럽트 지연의 측정이 없습니다. [RISC-V Privileged Architecture v20250508, §12.2.1의 leaf PTE 수정 예](https://docs.riscv.org/reference/isa/v20250508/_attachments/riscv-privileged.pdf#page=138)

```python
if hart not in self.awaiting or hart not in self.flushed:  # 미완료 대상의 이번 로컬 무효화가 끝났는지 확인합니다.
    raise RuntimeError("acknowledgement requires a matching local invalidation")  # 조건이 어긋난 통지를 오류로 표시합니다.
self.awaiting.remove(hart)  # 집합에서 해당 hart를 빼 남은 대상을 갱신합니다.
```

실습의 관측 함수는 별도로 모든 가상 TLB와 매핑 표를 검사합니다. 실제 OS가 원격 TLB를 직접 읽는 절차를 뜻하지 않습니다. 예제에서 무효화 대상이나 범위를 잘못 설정했을 때 완료 집계만으로는 놓치는 문제를 판정하기 위한 비교 기준입니다.

| 관측 시점 | 완료를 기다리는 hart | 이전 변환이 있는 hart | 모델의 이전 프레임 반환 판정 |
| --- | --- | --- | --- |
| 새 PTE 게시 직후 | 0, 1 | 0, 1 | 보류 |
| hart 0 무효화·완료 통지 직후 | 1 | 1 | 보류 |
| hart 1 무효화 직후, 완료 통지 전 | 1 | 없음 | 보류 |
| hart 1 완료 통지 직후 | 없음 | 없음 | 가능 |

실습 폴더에서 Python 3.10 이상으로 실행합니다.

```bash
python -B tlb_shootdown.py  # -B로 바이트코드 파일 생성을 끄고 모델의 관측 결과를 출력합니다.
python -B -m unittest -v  # -m으로 테스트 모듈을 실행하고, -v로 세부 결과를 표시합니다.
```

Python 3.13.14에서 [검사 6개](../../../예제_examples/공학기초_foundations/tlb-shootdown/test_tlb_shootdown.py)를 통과했습니다. 한 hart에서 PTE 수정 직후와 무효화 뒤를 대조했고, ASID 0과 전역 범위를 포함한 범위 대조 7개를 확인했습니다. 두 hart가 각각 무효화 뒤에 완료를 돌려주는 순서는 총 6가지입니다. 가능한 순서를 전부 실행한 결과 완료 전의 관측 24번은 모두 보류, 최종 6번은 모두 반환 가능이었습니다. 완료가 먼저 오거나, 대상 hart·ASID가 누락되거나, 같은 프레임을 참조하는 다른 매핑이 남으면 검사에서 이를 검출했습니다.

## English

A page-table update changes the authoritative translation. Hardware can still hold older cached translations. On RISC-V, `SFENCE.VMA` orders relevant implicit address-translation accesses on the executing hart and invalidates entries in scope. A multiprocessor path needs remote synchronization and evidence of completion before retiring mappings. Check separately for other users of the old frame, including aliases and device references. The Python lab uses symbolic pages and frames, covers seven scope cases and all six valid orders of two local invalidations and acknowledgements, and records outcomes from the host model. [RISC-V Privileged Architecture v20250508, §12.2.1](https://docs.riscv.org/reference/isa/v20250508/_attachments/riscv-privileged.pdf#page=137) · [Linux 6.12 TLB flushing](https://docs.kernel.org/6.12/core-api/cachetlb.html)
