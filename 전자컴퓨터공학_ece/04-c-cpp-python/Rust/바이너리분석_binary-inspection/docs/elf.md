# ELF 프로그램 헤더의 구조와 로드 계약

[소스](../src/elf.rs) · [테스트](../tests/elf.rs) · [readelf 대조](../tools/compare_readelf.py)

## 1. 왜 필요한가

부트·펌웨어 검증에서는 컴파일 성공과 실행 가능한 바이너리의 배치가 맞다는 사실을 구분해야 합니다. ELF Section Header는 링킹·디버그 정보 등에 이용되고 Program Header는 프로그램의 로드와 관련된 세그먼트를 설명합니다. 이 도구는 ET_EXEC 및 ET_DYN의 PT_LOAD만 조사하며 32비트/64비트 little-endian ELF를 대상으로 합니다. ET_REL, big-endian, 확장 프로그램 헤더 개수, 전체 ELF 사양 적합성은 다루지 않습니다.

## 2. 파일과 메모리의 관계

```text
File [p_offset, p_offset + p_filesz)
             |
             v
Virtual memory [p_vaddr, p_vaddr + p_filesz)
Zero-fill      [p_vaddr + p_filesz, p_vaddr + p_memsz)
```

p_memsz가 p_filesz보다 크면 그 차이에 해당하는 로드 메모리는 0으로 초기화할 부분을 뜻합니다. 파일에 이만큼의 0이 들어 있다는 뜻이 아닙니다. 이 도구는 실제 매핑이나 zero-fill을 수행하지 않습니다. gABI에서 p_paddr의 해석은 시스템별 조건에 따르므로 물리 주소나 실제 flash layout으로 단정하지 않습니다.

| 필드 | ELF32 오프셋 | ELF64 오프셋 |
|---|---:|---:|
| p_type | 0 | 0 |
| p_flags | 24 | 4 |
| p_offset | 4 | 8 |
| p_vaddr | 8 | 16 |
| p_paddr | 12 | 24 |
| p_filesz | 16 | 32 |
| p_memsz | 20 | 40 |
| p_align | 28 | 48 |

프로그램 헤더는 ELF32에서 32바이트, ELF64에서 56바이트입니다. 오프셋은 각 프로그램 헤더 시작 기준입니다. 구조체를 포인터로 캐스팅하지 않고 명시적으로 바이트를 읽습니다.

## 3. 구현의 검사 순서

- magic/class/endianness/version 및 ELF header 크기를 검사합니다.
- e_phoff, e_phnum, e_phentsize로 프로그램 헤더 표를 구성하되 checked_mul, checked_add, try_from으로 범위 오류를 거절합니다.
- PT_LOAD마다 p_filesz <= p_memsz를 검사하고 파일에서 소비하는 실제 바이트 범위와 가상 메모리의 덧셈 오버플로를 확인합니다.
- p_align이 0/1 이외라면 2의 거듭제곱인지, p_vaddr와 p_offset의 나머지가 같은지 검사합니다.
- PT_LOAD가 가상 주소의 비감소 순서인지 확인합니다.
- 별도의 check_entry는 file-backed executable bytes에 entry가 있는지 요구합니다. ARM ELF32에서는 하위 Thumb bit를 제외하고 주소를 비교합니다. 이는 펌웨어 분석용 추가 정책이며 모든 ET_DYN 공유 라이브러리가 따라야 하는 일반 규칙이 아닙니다.

## 4. 실제 관측 및 회귀 사례

x86-64 실제 링크 결과의 마지막 PT_LOAD는 p_filesz=0x1dc, p_memsz=0x408이었습니다. 차이는 0x22c=556바이트입니다. i386 ELF32 마지막 LOAD의 파일 크기 4와 메모리 크기 0x44의 차이는 64바이트입니다. 해당 차이는 초기화되지 않은 저장 영역 등을 로드 시 마련해야 함을 보여 줍니다. 테스트는 해당 실행의 모든 PT_LOAD 행 4개 및 3개에서 offset, vaddr, paddr, filesz, memsz, flags, align을 독립 readelf 결과와 대조했습니다.

별도의 합성 ELF 예제에서 프로그램 헤더가 잘리는 모든 길이 0~119, p_filesz > p_memsz, u64 overflow, 정렬 불일치, 확장 헤더 개수, non-executable 또는 zero-fill 영역 진입을 거절하는지 확인합니다.

## 5. 적용 한계

실제 부트로더는 CPU별 entry 및 ABI, 실행 권한, reserved memory, load address 정책, 겹치는 세그먼트의 실제 의미, image signature, dynamic relocation, cache maintenance를 추가로 처리해야 합니다. 이 코드는 이를 모두 구현한 loader나 ELF 보안 검증기가 아닙니다. 근거: [gABI 7.1 Program Header Entry 및 7.2 Segment Types](https://gabi.xinuos.com/elf/08-pheader.html).
