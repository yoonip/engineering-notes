# 시스템 C와 바이너리 읽기 | Systems C and Binary Inspection

[학습 목차](../README.md) · [운영체제와 펌웨어](04-운영체제와펌웨어_os-and-firmware.md)

칩의 상태를 확인하는 C 코드는 작은 정수, 포인터, 비트 필드를 많이 씁니다. 같은 소스를 호스트에서 시험할 때와 보드에 실행 파일을 넣을 때에는 정수 폭과 바이트 순서, 컴파일 대상, 실제 장치 접근 방식이 무엇인지 구분합니다.

## 값·주소·바이트를 나눠 읽기

| 표현 | 뜻 | 검증에서 필요한 이유 |
| --- | --- | --- |
| `uint32_t` | 제공되는 구현에서 정확히 32비트인 부호 없는 정수형입니다. | 레지스터나 메시지의 폭을 코드에 표시합니다. |
| `size_t` | `sizeof`의 결과형이며 객체의 크기를 표현하는 부호 없는 정수형입니다. | 길이와 인덱스를 해당 플랫폼의 크기 범위에서 다룹니다. |
| `uint8_t *p` | 8비트 원소를 가리키는 포인터입니다. | 버퍼에 놓인 원시 바이트를 앞에서부터 확인하기에 적합합니다. |
| `p[i]` | `*(p+i)`에 해당하며 `i`번째 원소를 읽거나 씁니다. | 공개 형식의 길이와 배열이 실제로 담고 있는 길이를 구분합니다. |
| `struct` | 서로 다른 필드를 하나의 객체로 묶습니다. 구현이 정렬을 위해 패딩을 넣을 수 있습니다. | 멤버를 직접 기록한 바이트 배열과 C 구조체의 배치가 같은지 함부로 가정할 수 없습니다. |
| `&`, `\|`, `^`, `<<`, `>>` | 비트 AND·OR·XOR와 좌우 이동입니다. | 플래그 조합과 필드 추출을 확인합니다. |

바이트 배열 `34 12`가 16비트 리틀 엔디언 값이라면 첫 바이트는 하위 8비트입니다. 계산은 `0x34 + (0x12 × 256) = 0x1234`입니다. 배열의 주소를 다른 자료형 포인터로 바꿔 바로 읽으면 정렬과 바이트 순서에 대한 가정이 들어갑니다. 인터페이스에서 폭·순서·길이를 정하고, 코드에서 바이트를 명시적으로 조합합니다. [C11 위원회 초안 N1570 §6.5, §6.7.2.1, §7.20](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf) · [Linux 비정렬 접근 문서](https://docs.kernel.org/core-api/unaligned-memory-access.html)

아래 한 줄은 이미 32비트 값으로 읽은 상태에서 비트 [5:4]만 해석합니다. `0x80000025`라면 두 비트는 `10₂`이므로 결과가 2입니다. 바이트 순서는 정수를 만들 때 적용되고, 비트 마스크는 그 정수에서 필드를 꺼낼 때 적용됩니다.

```c
return (status >> 4) & UINT32_C(0x3);  // 필드를 오른쪽 끝으로 옮긴 다음 두 비트만 남깁니다.
```

[상태 필드 C 예제](../실습_examples/register_field.c)의 네 입력은 필드 0·1·2·3과 주변 비트를 확인합니다. 코드는 로컬 변수만 다룹니다. 실제 장치 레지스터의 비트 의미, 읽기·쓰기 효과, 접근 폭은 하드웨어 매뉴얼에 따릅니다. [C 프레임 길이와 바이트 순서 예제](../../설계와검증사례_engineering-cases/이진프레임의길이와바이트순서_c-frame-bounds.md)

## 컴파일한 파일에서 무엇을 확인하나

```mermaid
flowchart LR
  C["C 소스와 헤더"] --> O["컴파일·어셈블한 목적 파일"]
  O --> L["링커로 결합한 실행 파일"]
  L --> R["로더가 적재하거나 펌웨어가 시작"]
  L --> D["심볼·역어셈블로 비교"]
```

Linux의 GNU 도구에서 다음 명령을 연습할 수 있습니다. 명령은 카테고리 폴더에서 실행합니다.

```sh
cc -std=c11 -g -O0 실습_examples/register_field.c -o register_field  # 디버그 정보를 포함한 교육용 실행 파일을 만듭니다.
readelf -h register_field  # ELF 헤더의 Machine, 바이트 순서, 비트 수를 확인합니다.
readelf -l register_field  # 로더가 사용할 프로그램 헤더와 세그먼트를 확인합니다.
objdump -d register_field  # 기계어를 어셈블리 명령으로 표시합니다.
./register_field  # 호스트에서 고정 입력 네 개의 결과를 확인합니다.
```

호스트용 실행 파일이 정상이어도 보드에서 같은 파일을 실행할 수 있는지는 ELF의 대상 CPU와 ABI, 로더에서 결정합니다. 특정 주소의 예외를 분석할 때는 장치에서 실행된 빌드와 정확히 맞는 실행 파일·심볼을 준비합니다. 디버그용 `-O0`와 제품에서 쓰는 최적화 옵션에서는 명령 배치와 실행 시간이 달라질 수 있습니다. 타이밍 오류라면 재현되는 빌드 옵션부터 기록합니다. [GNU readelf](https://sourceware.org/binutils/docs/binutils/readelf.html) · [GNU objdump](https://sourceware.org/binutils/docs/binutils/objdump.html) · [GNU GCC 최적화 옵션](https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html)

## 컴파일러·CPU·장치가 지키는 규칙

- `volatile`은 C 구현이 해당 객체의 접근을 다루는 규칙에 관여합니다. 스레드 사이의 원자성이나 DMA 완료, 하드웨어 캐시의 가시성을 보장하지 않습니다.
- 사용자 공간의 스레드 공유는 C 원자 타입이나 뮤텍스로 설계합니다. 여러 필드가 하나의 상태를 나타내면 모든 필드가 일관된 시점의 값이라는 조건도 필요합니다.
- Linux 커널의 MMIO 접근은 장치 접근자와 버스의 순서 규칙을 따릅니다. 장치 메모리에서 무슨 필드를 먼저 관측할지는 C의 포인터 선언만으로 결정되지 않습니다.
- DMA 버퍼는 방향, 소유권, 일관성, 완료 순서에 맞춰 관리합니다. 한 작업이 타임아웃을 반환해도 실제 장치 동작이 끝났는지는 장치 계약에서 별도로 확인합니다. [C11 초안 §5.1.2.4, §6.7.3, §7.17](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf) · [Linux 장치 I/O](https://docs.kernel.org/driver-api/device-io.html) · [Linux DMA 매핑](https://docs.kernel.org/core-api/dma-api-howto.html)

## 확인 문제

메시지의 길이는 32비트 숫자이고 수신 버퍼의 길이는 `size_t`입니다. 길이 필드를 16비트 변수에 넣은 뒤 검사하면 어떤 값이 문제를 보여줄까요? 입력이 `0x00010001`이면 16비트로 줄이는 과정에서 1이 됩니다. 먼저 원래 길이가 남은 바이트 수와 프로토콜 상한을 넘지 않는지 확인합니다.

## English summary

This chapter reads C values, byte layouts, and ELF files. It connects bit-field decoding, integer widths, alignment, and reproducible build artifacts to MMIO, concurrency, and DMA contracts.
