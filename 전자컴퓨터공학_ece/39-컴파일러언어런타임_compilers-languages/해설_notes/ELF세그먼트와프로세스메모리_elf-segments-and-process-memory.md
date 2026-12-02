# ELF 세그먼트와 Linux 프로세스 메모리 | ELF Segments and Linux Process Memory

Linux에서 실행 중인 프로그램의 주소가 ELF 파일에 적힌 주소와 다를 수 있습니다. 파일 속 위치, 링크할 때 기록한 가상 주소, 실행 중인 가상 주소가 서로 다른 값이기 때문입니다. 이 글에서는 `readelf -lW`의 `PT_LOAD`와 `/proc/<pid>/maps`의 시작 주소와 파일 오프셋을 맞춰, 그 차이를 계산합니다. MCU의 리셋 벡터와 초기화 코드는 [C 코드가 실행되기까지](C코드가실행되기까지_reset-to-main-and-toolchain.md)에서 다룹니다.

## 섹션과 적재 세그먼트

| 구분 | 보는 내용 | 도구와 예 |
| --- | --- | --- |
| 섹션(section) | 링커나 분석 도구가 코드, 초기값, 심볼, 디버그 정보 등을 구분하는 단위입니다. | `readelf -SW`에서 `.text`, `.data`, `.bss` 등과 파일상 위치를 확인합니다. |
| 프로그램 헤더(program header) | 메모리에 적재할 범위와 실행에 필요한 정보를 설명합니다. `PT_LOAD`는 적재할 세그먼트이며, `PT_INTERP`는 해당 ELF가 지정한 프로그램 인터프리터를 나타냅니다. | `readelf -lW`로 적재 세그먼트의 주소·크기·권한을 읽습니다. 섹션 표가 있는 파일에서는 그 아래의 Section to Segment mapping도 확인합니다. |
| 가상 메모리 영역(VMA) | 커널이 현재 프로세스에 표시하는 연속 가상 주소 범위와 속성입니다. | `/proc/<pid>/maps`의 행 하나가 주소 구간, 권한, 파일 오프셋, 장치 번호, inode 및 이름을 보여 줍니다. |

세그먼트 하나가 여러 섹션의 내용을 포함할 수 있습니다. 예를 들어 `.text`와 이웃한 읽기 전용 영역이 한 세그먼트에 들어갈 수 있고, 초기값이 있는 `.data`와 파일 저장 공간이 없는 `.bss`가 같은 쓰기 세그먼트에 포함될 수 있습니다. 실행 중에는 페이지 단위로 매핑하고 권한을 바꾸므로, 최종 VMA가 세그먼트 하나와 정확히 대응한다고 가정하면 일부 주소를 놓칩니다. [ELF gABI 4.3 초안, Program Loading](https://gabi.xinuos.com/elf/07-pheader.html) · [GNU readelf 옵션](https://sourceware.org/binutils/docs/binutils/readelf.html) · [Linux 커널의 proc 문서](https://docs.kernel.org/filesystems/proc.html#process-specific-subdirectories)

```mermaid
flowchart LR
  S["섹션 헤더<br/>코드·데이터·심볼"] --> L["링크된 ELF 파일"]
  L -->|readelf -lW| H["프로그램 헤더<br/>PT_LOAD의 주소·크기·권한"]
  H --> M["로더의 페이지 매핑<br/>파일 데이터와 0 초기화 영역"]
  M --> V["프로세스 가상 주소<br/>proc maps의 범위·권한·파일 오프셋"]
  D["실행 중 권한 변경"] --> V
```

## PT_LOAD의 열과 페이지 경계

| 필드 | 의미 |
| --- | --- |
| `p_offset` | 파일 시작점에서 세그먼트의 처음까지 바이트 단위 거리입니다. |
| `p_vaddr` | 링크 시 기록한 첫 바이트의 가상 주소입니다. 실행 중 주소와의 차이는 해당 이미지의 load bias로 설명합니다. |
| `p_filesz` | 파일에서 가져올 길이입니다. |
| `p_memsz` | 메모리에서 차지하는 길이입니다. `p_memsz > p_filesz`이면 그 차이만큼 `p_vaddr + p_filesz` 뒤에 0으로 초기화되는 영역이 이어집니다. |
| `p_flags` | ELF가 제시하는 읽기(R)·쓰기(W)·실행(E) 권한입니다. `readelf`의 E는 실행을 뜻하며, `maps`에서는 `x`로 표시됩니다. |
| `p_align` | 파일과 메모리 배치의 정렬 조건입니다. 값이 0 또는 1이면 추가 정렬 조건이 없습니다. 적재되는 프로세스 세그먼트에서는 페이지 크기로 나눈 `p_offset`과 `p_vaddr`의 나머지가 같습니다. |

파일 매핑은 페이지 경계에서 시작합니다. 아래 가상 파일의 데이터 세그먼트에서 `p_offset = 0x2dd0`, `p_vaddr = 0x3dd0`, 페이지 크기는 `0x1000`입니다. 둘 다 페이지 안에서 `0xdd0`만큼 들어간 위치입니다. 따라서 첫 매핑의 파일 오프셋은 `0x2000`, 대응하는 링크 주소의 페이지 시작은 `0x3000`입니다. 파일에 나온 세그먼트 시작 주소와 `maps` 행의 시작 주소가 이 차이만큼 다를 수 있습니다. 실제 대상에서는 `getconf PAGESIZE`로 페이지 크기를 확인하고 해당 ABI의 정렬 조건을 살펴봅니다. [ELF gABI, Program Header와 Base Address](https://gabi.xinuos.com/elf/07-pheader.html)

## 가상 ELF와 매핑의 주소 계산

[실습 스크립트](../../../예제_examples/공학기초_foundations/elf-process/check_segments.py)는 ELF64 헤더가 있는 열람용 파일을 만들 수 있습니다. 아래 표의 세 적재 헤더는 Windows 호스트에서 이 파일을 생성한 뒤 GNU `readelf -h -lW`로 직접 읽은 값입니다. 실행 코드는 포함되어 있지 않으며 열람만 합니다. Windows 환경에서 WSL Linux 배포판이 없었으므로, 그다음 `maps` 표는 같은 주소 배치를 설명하기 위해 구성한 가상 값입니다.

| LOAD | Offset | VirtAddr | FileSiz | MemSiz | Flg |
| --- | ---: | ---: | ---: | ---: | --- |
| 헤더 쪽 | `0x0000` | `0x0000` | `0x0300` | `0x0300` | `R` |
| 코드의 위치 | `0x1000` | `0x1000` | `0x0180` | `0x0180` | `R E` |
| 데이터 쪽 | `0x2dd0` | `0x3dd0` | `0x0248` | `0x2230` | `RW` |

```text
555550000000-555550001000 r--p 00000000 08:01 4242 /tmp/demo
555550001000-555550002000 r-xp 00001000 08:01 4242 /tmp/demo
555550003000-555550004000 r--p 00002000 08:01 4242 /tmp/demo
555550004000-555550005000 rw-p 00003000 08:01 4242 /tmp/demo
555550005000-555550006000 rw-p 00000000 00:00 0
```

1. 실행 권한 `r-xp`가 있는 행의 파일 오프셋 `0x1000`은 코드 LOAD의 파일 페이지와 맞습니다. 그 행의 시작 `0x555550001000`에서 링크 주소 `0x1000`을 빼면 load bias `0x555550000000`입니다. 데이터 시작 페이지도 `0x555550003000 - 0x3000`을 계산하면 같은 bias가 나옵니다. 공유 라이브러리는 별도 이미지이므로 이 계산을 이미지마다 합니다.
2. 데이터 세그먼트의 첫 주소는 bias에 `0x3dd0`을 더한 `0x555550003dd0`입니다. 실행 주소 `0x555550004008`은 그 시작에서 `0x238`만큼 떨어져 있습니다. 이 값은 `p_filesz=0x248`보다 작으므로 대응하는 파일 오프셋은 `0x2dd0 + 0x238 = 0x3008`입니다.
3. 파일로부터 초기화된 마지막 바이트는 실행 주소 `0x555550004017`입니다. 다음 바이트부터 세그먼트 끝 `0x555550006000` 직전까지의 `0x1fe8`바이트(8,168바이트)는 0 초기화 대상입니다. 이 예에서는 일부가 파일 이름이 붙은 마지막 페이지 안에 남고, 뒤의 한 페이지는 익명 매핑으로 나타납니다. `maps`에서 파일 이름을 확인해도 `p_filesz` 너머의 바이트까지 파일에서 왔다고 판단할 수 없습니다.
4. `p`는 private 매핑을 뜻합니다. 표에서는 `0x555550003000`부터 한 페이지를 동적 로더가 재배치 뒤 읽기 전용으로 바꿨다고 가정합니다. ELF의 `RW` 데이터 LOAD에 대해 `maps`에서 `r--p`와 `rw-p`가 모두 나타날 수 있는 이유입니다. 열람용 파일에는 그 예를 위한 `PT_GNU_RELRO` 헤더도 들어 있습니다. 지원되는 실제 환경에서 로더가 재배치 뒤 이 범위를 읽기 전용으로 보호합니다. [ELF gABI, Base Address와 Segment Permissions](https://gabi.xinuos.com/elf/07-pheader.html#base-address) · [GNU ld, `relro`](https://sourceware.org/binutils/docs/ld/Options.html) · [Linux `proc_pid_maps(5)`](https://man7.org/linux/man-pages/man5/proc_pid_maps.5.html)

0 초기화는 프로그램이 해당 메모리를 변경하기 전의 상태를 설명합니다. `.bss` 변수에 값을 쓰면 이후 메모리 값도 달라집니다. `maps`는 가상 주소와 권한을 보여 주므로 물리 주소나 실제 저장 값은 이 표에서 알 수 없습니다.

## Linux에서 직접 비교하기

아래 명령은 자신이 시작한 짧은 테스트 프로세스를 대상으로 합니다. `readlink` 결과가 `sleep`을 가리키는 것을 확인한 뒤 이어서 실행합니다. 프로그램과 운영 환경에 따라 세그먼트 수와 실제 권한, 주소가 예와 다를 수 있습니다. 이 명령은 Linux에서 재현할 수 있도록 적었습니다.

```bash
sleep 60 &                                  # &로 실행 파일을 60초 동안 백그라운드에서 실행합니다.
demo_pid=$!                                 # $!는 방금 시작한 백그라운드 프로세스의 PID입니다.
readlink "/proc/$demo_pid/exe"                # 프로세스가 실행한 파일을 가리키는 링크를 확인합니다.
getconf PAGESIZE                             # 대상 프로세스의 주소 계산에 쓸 시스템 페이지 크기를 확인합니다.
readelf -h -lW "/proc/$demo_pid/exe"          # -h는 파일 헤더, -l은 프로그램 헤더, -W는 넓은 출력입니다.
readelf -SW "/proc/$demo_pid/exe"             # -S로 섹션 헤더를 따로 표시합니다.
cat "/proc/$demo_pid/maps"                    # 파일 매핑과 익명 매핑의 시작·끝, 권한, 오프셋을 읽습니다.
```

주소를 맞출 때는 먼저 `maps`의 장치 번호·inode·경로로 어느 파일의 코드인지 찾습니다. 실행 파일이 교체됐거나 프로세스가 다른 마운트 공간에서 시작됐으면, 현재 셸의 같은 경로를 읽을 때 다른 파일을 볼 수 있습니다. 실행 중 주소에서 bias를 빼서 링크 주소를 구한 뒤, 같은 빌드의 심볼 또는 디버그 정보와 대조합니다. 대상 주소에 권한이 예상보다 좁아 보이면 `PT_GNU_RELRO` 등 로딩 뒤 바뀐 상태와 관측 시점을 확인합니다. [Linux 커널의 proc 문서](https://docs.kernel.org/filesystems/proc.html#process-specific-subdirectories) · [GNU readelf 옵션](https://sourceware.org/binutils/docs/binutils/readelf.html)

## 오프라인 실습과 실행 결과

[실습 스크립트](../../../예제_examples/공학기초_foundations/elf-process/check_segments.py)를 내려받은 폴더에서 실행합니다. Python 3 표준 라이브러리만 사용합니다. `--emit-elf`를 쓰면 새로운 검사 파일을 만들며, 같은 이름의 파일이 있으면 덮어쓰지 않습니다.

```bash
python -B check_segments.py                     # 주소 계산과 미리 정한 기대값을 확인합니다.
python -B check_segments.py --emit-elf inspect.elf  # 새 ELF 검사 파일을 생성합니다.
readelf -h -lW inspect.elf                      # 생성한 파일의 헤더를 검사합니다.
```

파일 안의 바이트를 가리킬 수 있는지 판정하는 구간은 다음과 같습니다. `bias`와 `DATA_VADDR`을 빼고 남은 `delta`는 데이터 세그먼트 시작에서 얼마나 떨어졌는지를 나타냅니다.

```python
delta = address - bias - DATA_VADDR  # 실행 주소를 세그먼트 시작 기준 상대 거리로 바꿉니다.
if 0 <= delta < DATA_FILESZ:  # 연쇄 비교로 파일 초기값을 가져오는 범위인지 확인합니다.
    return ("file", DATA_OFFSET + delta)  # 튜플의 두 번째 값으로 대응하는 파일 오프셋을 돌려줍니다.
if DATA_FILESZ <= delta < DATA_MEMSZ:  # 파일 크기 끝부터 메모리 범위 끝 전까지를 검사합니다.
    return ("zero_fill", None)  # 대응하는 파일 바이트가 없다는 의미로 None을 반환합니다.
return ("outside_segment", None)  # 이 데이터 세그먼트의 범위를 벗어난 주소입니다.
```

Windows Python 3.13.14에서 데이터 세그먼트의 앞·뒤 경계와 파일 초기값에서 0 초기화로 바뀌는 지점 등 7개 주소를 확인했습니다. GNU `readelf` 2.47.20260726은 생성 파일에서 LOAD 3개와 `GNU_RELRO` 1개를 읽었습니다. 아래는 Python 실행 기록의 일부입니다.

```text
text and data load bias: 0x555550000000
zero-fill length: 8168 bytes
0x555550004008  file  file offset 0x3008
0x555550004017  file  file offset 0x3017
0x555550004018  zero_fill
0x555550005fff  zero_fill
0x555550006000  outside_segment
PASS 7/7 address cases
```

## English

This note relates ELF sections and loadable segments to Linux virtual memory areas. It works through page rounding, load bias, and the exact boundary between bytes initialized from a file and the zero-filled tail. The example file was inspected with GNU readelf on a Windows host. Its process mappings are synthetic, and a separate Linux command sequence shows how to reproduce the comparison with a live test process.
