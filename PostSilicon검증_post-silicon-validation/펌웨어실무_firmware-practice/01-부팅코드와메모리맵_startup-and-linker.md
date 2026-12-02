# 부팅 코드와 메모리 맵 | Startup Code and Linker Maps

[펌웨어 실무 목차](README.md) · [운영체제와 펌웨어](../기초와실무_core/04-운영체제와펌웨어_os-and-firmware.md) · [시스템 C와 바이너리](../기초와실무_core/13-시스템C와바이너리_systems-c-and-binaries.md)

전원을 넣었는데 UART 첫 줄이 나오지 않는 경우, 곧바로 UART 설정부터 바꾸기보다 CPU가 어느 주소에서 실행을 시작했는지 확인합니다. 리셋 진입 주소, 초기 스택, RAM을 사용할 수 있는 시점, C 초기화, 첫 장치 초기화는 서로 다른 경계입니다. 빌드에서 만든 ELF와 맵 파일을 실험 장비의 실제 프로그램 카운터와 맞춰 보면 소스 코드에 보이지 않는 문제를 찾을 수 있습니다.

## 문서에서 빌드 산출물로

| 자료 | 찾을 정보 | 확인할 결과 |
| --- | --- | --- |
| CPU·SoC 참조 설명서 | 리셋 시 진입 규칙, 초기 메모리, 부팅 모드에 따른 주소 별칭 | 현재 모드에서 무엇을 실행해야 하는지 적습니다. |
| 보드 회로도와 메모리 맵 | 플래시·SRAM·DDR의 실제 연결과 초기 사용 가능 범위 | 첫 코드와 스택이 접근할 메모리를 확인합니다. |
| 링커 스크립트와 맵 파일 | 섹션 배치, 시작·끝 심볼, 스택 경계와 예약 메모리 | 각 범위가 겹치지 않고 메모리 예산에 들어가는지 검토합니다. |
| ELF와 배포 이미지 | 엔트리, 구간, 심볼, 주소가 있는 포맷과 원시 바이트를 구분합니다. | 읽은 로그와 동일한 빌드인지, 부트로더가 어느 위치에 배치하는지 확인합니다. |
| 초기 관측 기록 | 리셋 원인, 정지 PC, MSP, 단계 번호, 예외 상태 | 마지막으로 성공한 경계를 재현할 수 있게 기록합니다. |

CMSIS의 Cortex-M 시작 코드 예에서는 벡터 표의 첫 항목이 초기 메인 스택 포인터(MSP)이고 다음 항목이 리셋 핸들러입니다. 리셋 핸들러는 보통 `SystemInit()`을 호출하고 C/C++ 런타임 시작 코드에 실행을 넘깁니다. C 초기화와 그 밖의 보드 초기화를 어디서 하는지는 시작 코드와 라이브러리에 따라 달라집니다. 예를 들어 외부 RAM에 초기화할 데이터가 있다면 복사하기 전에 그 RAM에 접근할 수 있어야 합니다. 다른 ISA나 SoC에는 리셋 진입 방식이 다를 수 있습니다. [Arm CMSIS-Core Cortex-M, Startup File](https://arm-software.github.io/CMSIS_6/latest/Core/startup_c_pg.html)

```mermaid
flowchart LR
  R["리셋 또는 부트로더 인계"] --> V["진입 주소와 초기 스택"]
  V --> S["초기에 쓰는 메모리와 클록 준비"]
  S --> D["초기 데이터 복사와 0 초기화"]
  D --> C["런타임과 main 진입"]
  C --> U["장치 초기화와 첫 로그"]
```

## 같은 섹션의 두 주소

GNU 링커에서 VMA는 실행 중 사용하는 주소이고 LMA는 이미지를 저장하거나 적재하는 주소입니다. ROM에서 실행하는 펌웨어라면 읽고 쓸 초기값이 있는 `.data`의 초기 바이트는 플래시에 있고 실행할 때는 RAM을 사용합니다. 다음은 동작 원리를 읽기 위해 설정한 가상 빌드입니다. [GNU ld, Output Section LMA](https://sourceware.org/binutils/docs/ld/Output-Section-LMA.html) · [GNU ld, MEMORY](https://sourceware.org/binutils/docs/ld/MEMORY.html)

| 섹션 | 실행 영역의 가상 주소 | 이미지 또는 초기화 동작 |
| --- | --- | --- |
| 벡터 표·`.text`·`.rodata` | 플래시의 보드별 시작 영역 | 이 예에서는 저장 위치와 실행 위치를 같은 영역에 둡니다. |
| `.data` 16 B | `0x2000_0100–0x2000_010F` | 플래시 `0x0800_1000`에 있는 초기값 16 B를 RAM에 복사합니다. |
| `.bss` 32 B | `0x2000_0110–0x2000_012F` | 시작 코드가 해당 범위를 0으로 만듭니다. |
| `.noinit` 16 B | `0x2000_0130–0x2000_013F` | 프로젝트의 링커와 시작 코드에서 이 범위를 초기화 대상에서 제외한다고 가정합니다. |

가상 주소에서 끝 심볼은 관례상 범위 밖 첫 주소로 두었습니다. 예를 들어 `.bss`가 `0x2000_0110`부터 `0x2000_0130` 직전까지라면 크기는 `0x20`, 곧 32 B입니다. 복사·초기화 루프에서 끝 주소를 포함하면 바로 다음 영역을 덮을 수 있습니다. 링커 맵에서 영역이 맞더라도 시작 코드의 복사 단위, 바이트 수, 정렬과 분기 조건을 따로 읽습니다.

`.noinit`이라는 섹션 이름만으로 재부팅 후 보존을 보장할 수는 없습니다. 툴체인에서 해당 섹션을 초기화하지 않도록 정의하고, 해당 RAM과 부트로더가 선택한 리셋에서도 그 내용을 유지하는지 확인합니다. 이전 오류를 저장하는 구조에는 판본·길이·유효 표시처럼 오래된 데이터를 구별하는 필드를 둡니다. 벡터 표를 링커가 참조 없는 입력 섹션으로 판단해 제거하지 않는지도 확인합니다. GNU의 섹션 삭제 옵션을 쓰는 프로젝트에서는 스크립트에서 해당 벡터 입력 섹션을 `KEEP()`으로 유지할 수 있습니다. [GCC 변수 속성, noinit](https://gcc.gnu.org/onlinedocs/gcc/Common-Attributes.html#index-noinit-variable-attribute) · [GNU ld, KEEP](https://sourceware.org/binutils/docs/ld/Input-Section-Keep.html)

## 빌드 파일에서 읽어 볼 항목

다음 명령은 이미 빌드된 가상의 `firmware.elf`와 `firmware.map`을 읽습니다. GNU 도구 이름은 툴체인에 따라 `arm-none-eabi-` 등의 접두사가 붙을 수 있습니다. 맵 파일의 표기와 심볼 이름은 프로젝트 설정을 확인합니다. [GNU readelf](https://sourceware.org/binutils/docs/binutils/readelf.html) · [GNU objdump](https://sourceware.org/binutils/docs/binutils/objdump.html)

```sh
readelf -h firmware.elf  # ELF 대상 ISA와 엔트리 주소를 확인합니다.
objdump -h firmware.elf  # 출력 섹션의 크기·VMA·LMA를 확인합니다.
readelf -l firmware.elf  # 로더가 사용하는 프로그램 헤더와 구간을 읽습니다.
readelf -sW firmware.elf  # 시작 함수와 C 초기화 범위 심볼을 함께 봅니다.
grep -E 'Reset_Handler|\.data|\.bss|\.noinit' firmware.map  # 맵 파일에서 예시 이름을 찾습니다.
```

ELF 헤더의 엔트리만 보고 CPU가 리셋에서 실제로 그 주소를 읽는다고 결론을 내릴 수는 없습니다. 벡터 표, ROM 부트 모드, 부트로더가 인계하는 실행 주소도 함께 조회합니다. 디버거를 붙여 초기 RAM을 채우거나 리셋 상태를 바꾸면 평소 부팅과 다른 조건이 될 수 있으므로 디버거 연결 여부를 기록합니다.

## 오프라인 실습 · 0 초기화가 다음 영역을 건드린 경우

아래 코드는 호스트 배열만 사용합니다. 가상 레이아웃에서 바이트 단위 복사와 0 초기화를 수행하고 경계의 유효 표시가 달라지는 첫 위치를 찾습니다. 직접 작성한 학습용 C 모델이며 보드나 저장장치에는 접근하지 않습니다.

```c
#include <stddef.h>  // 배열 길이와 인덱스에 쓰는 size_t를 사용합니다.
#include <stdint.h>  // 8비트 부호 없는 바이트 형식을 사용합니다.
#include <stdio.h>   // 결과를 한 줄씩 표시하는 puts를 사용합니다.
#include <string.h>  // 고정 길이 데이터 복사와 비교에 씁니다.

static int startup_ok(int extra_zero) {  // 끝 주소를 포함하는 실수를 인자로 선택합니다.
    const uint8_t flash[] = {1u, 2u, 3u, 4u};  // 플래시에 있을 초기값을 호스트 배열로 만듭니다.
    uint8_t ram[] = {9u, 9u, 9u, 9u, 9u, 9u, 9u, 9u, 0xa5u, 0x5au};  // 마지막 두 바이트를 보존합니다.
    size_t bss_end = extra_zero ? 9u : 8u;  // 버그가 있을 때 보존 범위 첫 바이트까지 포함합니다.
    memcpy(ram, flash, sizeof flash);  // 초기값을 RAM의 가상 .data에 복사합니다.
    for (size_t i = sizeof flash; i < bss_end; ++i) {  // 0으로 만들 범위를 한 바이트씩 방문합니다.
        ram[i] = 0u;  // .bss 초기화를 모사합니다.
    }
    if (memcmp(ram, flash, sizeof flash) != 0) return 0;  // 복사한 데이터가 다르면 실패입니다.
    for (size_t i = 4u; i < 8u; ++i) {  // 독립 기대값의 .bss 범위를 직접 검사합니다.
        if (ram[i] != 0u) return 0;  // 하나라도 0이 아니면 실패입니다.
    }
    return ram[8] == 0xa5u && ram[9] == 0x5au;  // 두 보존 바이트가 유지됐는지 확인합니다.
}

int main(void) {  // 정상 조건과 잘못된 조건을 별도로 판정합니다.
    int normal = startup_ok(0);  // 끝 주소를 제외한 정상 동작입니다.
    int extra = startup_ok(1);  // 범위를 한 바이트 늘린 잘못된 동작입니다.
    puts(normal ? "NORMAL=PASS" : "NORMAL=FAIL");  // 정상 비교 결과를 출력합니다.
    puts(!extra ? "BOUNDARY=DETECTED" : "BOUNDARY=MISSED");  // 경계 오류가 검출됐는지 출력합니다.
    return normal && !extra ? 0 : 1;  // 두 기대값을 모두 만족하면 0을 반환합니다.
}
```

실습 코드의 로컬 실행 결과는 `NORMAL=PASS`와 `BOUNDARY=DETECTED`입니다. 보드에서 비슷한 증상이 나면 초기화 앞뒤의 같은 주소를 비교할 수 있도록 해당 메모리를 언제 처음 쓸 수 있는지부터 확인합니다. 그다음 링크의 시작·끝 심볼, 실제 초기화 명령, 리셋 종류, 첫 예외를 한 기록에 모읍니다. 장비에서 어느 상태까지 보존되는지 확정하려면 실물의 리셋·메모리 시험이 필요합니다.

## English summary

Read the reset vector, stack, ELF, and map file together. VMA and LMA explain why initialized data is copied into RAM, and a host-only boundary exercise catches a zero-initialization range that overlaps retained data.
