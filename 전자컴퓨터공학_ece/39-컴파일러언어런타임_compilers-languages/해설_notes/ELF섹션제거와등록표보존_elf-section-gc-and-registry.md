# ELF 섹션 제거와 등록표 보존 | ELF Section Garbage Collection and Registry Retention

[컴파일러와 언어 런타임](../README.md) · [English](#english)

펌웨어에서 여러 모듈이 각각 자기 초기화 함수나 진단 항목을 등록한다고 가정합니다. 공통 코드는 등록표의 시작과 끝만 받아 순회하고, 모듈마다 어떤 함수가 등록됐는지는 빌드할 때 결정합니다. 이 방식에서는 구현 함수가 소스에 있고 빌드와 부팅도 성공했는데, 릴리스 이미지에서만 등록표가 비어 있을 수 있습니다. 어느 단계에서 빠졌는지 확인하려면 컴파일한 `.o`, 정적 라이브러리 `.a`, 최종 ELF를 차례로 봐야 합니다.

실제로 Zephyr 4.2.0은 같은 크기의 구조체를 한 영역에 모으는 iterable section을 제공합니다. 각 모듈에서 `STRUCT_SECTION_ITERABLE`로 항목을 만들고, 링커가 생성한 경계 안에서 `STRUCT_SECTION_FOREACH`로 순회합니다. 아래 실습은 등록표와 함수 주소가 링크 결과에 어떻게 남는지 재현하는 독립적인 축소 예제입니다. [Zephyr 4.2.0, Iterable Sections](https://docs.zephyrproject.org/4.2.0/kernel/iterable_sections/index.html) · [Zephyr 4.2.0, Iterable Sections API](https://docs.zephyrproject.org/4.2.0/doxygen/html/group__iterable__section__apis.html)

## 실행 파일에서 등록표가 사라지는 세 단계

섹션(section)은 명령, 초기값, 심볼 등 성격이 같은 정보를 모으는 ELF의 단위입니다. 컴파일러가 만든 `.o`에는 입력 섹션이 있고, 링커는 그중 필요한 입력 섹션을 출력 섹션으로 모읍니다. 예제의 `.service_registry.10`과 `.service_registry.20`은 서로 다른 입력 섹션이며 최종 파일에서는 `.service_registry` 하나로 모입니다. 프로그램을 실행할 때 어느 범위를 메모리에 매핑하는지는 ELF의 프로그램 헤더가 기술합니다. [ELF 세그먼트와 프로세스 메모리](ELF세그먼트와프로세스메모리_elf-segments-and-process-memory.md)

| 지점 | 항목이 빠지는 이유 | 확인할 단서 |
| --- | --- | --- |
| 컴파일 | 직접 참조되지 않는 정적 변수의 정의가 오브젝트에 나오지 않을 수 있습니다. | `readelf -WS`로 입력 섹션, `readelf -Ws`로 심볼을 봅니다. |
| 아카이브 멤버 선택 | 라이브러리 이름을 링크 명령에 적었어도, 미해결 심볼을 제공할 필요가 없는 멤버는 링크 대상에 들어오지 않을 수 있습니다. | `ar t`로 라이브러리의 목록을 보고 링크 맵으로 실제 포함 여부를 확인합니다. |
| 링크 시 섹션 제거 | `--gc-sections`를 쓰면 링크에 참여한 오브젝트에서도 참조 경로가 끊긴 입력 섹션을 버릴 수 있습니다. | `--print-gc-sections`와 최종 ELF를 대조합니다. |

GCC와 Clang에서 `__attribute__((used))`는 직접 읽는 코드가 없어도 정의를 오브젝트 파일에 내보내도록 요청합니다. `section("…")`은 내보낸 정의를 어느 입력 섹션에 넣을지 지정합니다. 예제의 `unreferenced_entry`는 `unused`를 붙였지만 최적화한 오브젝트에서 빠졌습니다. `unused`는 미사용 경고를 다루는 속성이고 `used`는 정의를 내보내는 속성입니다. 지원되는 ELF 툴체인의 `retain`은 링크 시 섹션 제거에 대응하는 별도 속성입니다. 아카이브 멤버 선택도 빌드에 맞게 해결해야 합니다. [GCC, Common Attributes의 section·unused·used·retain](https://gcc.gnu.org/onlinedocs/gcc/Common-Attributes.html) · [Clang, retain과 아카이브 선택](https://clang.llvm.org/docs/AttributeReference.html#retain)

```c
__attribute__((used, section(".service_registry.10")))  // 정의를 오브젝트에 내보내고 입력 섹션의 이름을 정합니다.
static const struct service_entry builtin_entry = {11, builtin_handler};  // 내부 연결을 가진 상수에 ID와 함수 주소를 저장합니다.
```

## 링크가 참조를 따라가는 방식

재배치(relocation)는 아직 최종 주소를 모르는 위치와 그 위치가 참조하는 대상을 기록합니다. 먼저 `readelf -Wr builtin.o`로 등록 항목의 두 번째 필드에 붙은 재배치를 찾습니다. 실습에서는 `.rela.service_registry.10`의 오프셋 `0x08`에서 `.text.builtin_handler`를 가리키는 `R_X86_64_64` 항목이 나옵니다. 오프셋이 8인 이유는 앞 필드인 ID가 8바이트를 차지하기 때문입니다. 링크가 끝나면 해당 필드의 실제 8바이트에 함수의 주소가 들어갑니다.

GNU `ld`의 `--gc-sections`는 진입점, 명령행에서 요구한 심볼 등을 포함하는 입력 섹션에서 시작해 재배치가 가리키는 입력 섹션을 따라갑니다. `KEEP()`은 보존해야 하는 입력 섹션을 스크립트에 표시합니다. 이 실습에서는 등록표를 보존하면 등록표가 가리키는 함수도 남습니다. 그 함수에서 등록 항목을 거꾸로 참조하지는 않습니다. 따라서 `-u addon_handler`로 함수만 남긴 경우에도 `KEEP()`을 빼면 표는 비어 있습니다. `-ffunction-sections`와 `-fdata-sections`는 가능한 경우 함수와 데이터 항목을 별도 입력 섹션에 두어 이 판단을 세밀하게 할 수 있게 합니다. [GNU ld, --gc-sections](https://sourceware.org/binutils/docs/ld/Options.html) · [GNU ld §3.6.4.4, KEEP](https://sourceware.org/binutils/docs/ld/Input-Section-Keep.html) · [GCC, Optimize Options](https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html)

```ld
.service_registry :                      /* 이 이름의 출력 섹션을 정의합니다. */
{                                        /* 출력 섹션의 내용을 여는 중괄호입니다. */
    __registry_begin = .;                 /* .은 현재 배치 주소입니다. 표의 첫 주소에 이름을 붙입니다. */
    KEEP(*(SORT_BY_NAME(.service_registry.*))) /* 모든 입력 파일의 일치 섹션을 이름순으로 모아 보존합니다. */
    __registry_end = .;                   /* 마지막 항목 다음 주소에 이름을 붙입니다. */
} :constants                             /* 스크립트에서 정한 읽기 전용 적재 세그먼트에 배치합니다. */
```

`SORT_BY_NAME`은 이름을 문자열로 정렬합니다. 순서를 이름에 담을 때는 `.02`, `.10`처럼 자릿수를 맞추는 것이 좋습니다. 항목 1개는 이 x86-64 예제에서 `8 + 8 = 16`바이트이고, 두 개를 넣으면 끝 주소에서 시작 주소를 뺀 값은 32입니다. 다른 보드로 옮길 때에는 포인터 폭과 구조체 정렬을 ABI에 맞춰 확인합니다. 더 큰 정렬을 요구하는 항목을 섞으면 중간에 패딩이 생길 수 있으므로, 단순히 전체 바이트를 구조체 크기로 나눈 값에만 의존하지 않습니다. [GNU ld §3.6.4.2, Input Section Wildcards](https://sourceware.org/binutils/docs/ld/Input-Section-Wildcards.html)

## KEEP을 써도 라이브러리의 항목이 빠질 때

일반적인 정적 아카이브는 여러 오브젝트를 묶어 둔 파일입니다. `addon.o`를 링크 명령의 입력으로 직접 넘기면 오브젝트가 참여합니다. 같은 오브젝트를 `libaddon.a`에 넣으면, 필요한 심볼을 제공하는 멤버만 선택되는 방식이 적용됩니다. `KEEP()`으로 명시한 이름과 일치하더라도 선택되지 않은 아카이브 멤버는 이 사례의 링크에 들어오지 않습니다. 실습에서 `-u addon_handler`는 그 심볼을 명령행에서 요구해 멤버를 끌어오고, `KEEP()`은 그 안의 별도 등록 항목을 보존합니다. [GNU ld, -l과 -u](https://sourceware.org/binutils/docs/ld/Options.html)

여러 멤버를 모두 포함할 필요가 있는 전용 라이브러리라면 `--whole-archive`와 `--no-whole-archive`로 범위를 제한할 수 있습니다. 이 옵션은 아카이브에서 멤버를 가져오는 방법을 바꿉니다. 개별 섹션의 제거 여부는 그다음 단계에서 따로 결정됩니다. 모듈 목록이 작거나 명시적 의존성을 남기고 싶다면 C 코드에서 등록 함수를 직접 호출하거나 등록 배열을 명시적으로 참조하는 구조도 가능합니다. [GNU ld, --whole-archive와 --no-whole-archive](https://sourceware.org/binutils/docs/ld/Options.html)

## x86-64 ELF로 두 종류의 누락을 재현합니다

[기본 등록 항목의 C 소스](../../../예제_examples/공학기초_foundations/elf-section-gc/builtin.c), [아카이브에 넣을 항목](../../../예제_examples/공학기초_foundations/elf-section-gc/addon.c), [등록 구조체](../../../예제_examples/공학기초_foundations/elf-section-gc/registry.h), [링커 스크립트](../../../예제_examples/공학기초_foundations/elf-section-gc/registry.ld)를 사용합니다. [검증 스크립트](../../../예제_examples/공학기초_foundations/elf-section-gc/verify_elf_gc.py)는 `KEEP()`의 유무만 다른 스크립트를 만들고, 섹션 제거와 아카이브 멤버 선택을 조합해 여섯 파일을 링크합니다.

| 링크 조건 | 등록표의 실제 바이트와 ID | 추가 단서 |
| --- | --- | --- |
| 섹션 제거 끔 | 16바이트, ID 11 | 호출하지 않는 `unused_probe` 코드도 남습니다. |
| 섹션 제거 켬, KEEP 없음 | 0바이트 | 시작과 끝 심볼이 같고 `builtin_handler`가 사라졌습니다. |
| 섹션 제거 켬, KEEP 적용 | 16바이트, ID 11 | 등록 항목과 해당 함수가 남고 `unused_probe`는 사라졌습니다. |
| KEEP 적용, 아카이브만 추가 | 16바이트, ID 11 | `addon.o`는 선택되지 않았습니다. |
| KEEP 적용, 아카이브에 `-u addon_handler` | 32바이트, ID 11·22 | 두 항목의 함수 포인터가 각 함수의 심볼 주소와 일치합니다. |
| KEEP 없이 아카이브에 `-u addon_handler` | 0바이트 | `addon_handler` 심볼은 남고 등록 항목은 사라졌습니다. |

독립 기대값으로 항목 ID, 항목의 수, 각 ID가 가리켜야 할 함수 이름을 정했습니다. 검증은 섹션 헤더로 파일의 바이트 범위를 찾고, 그 바이트를 읽어 8바이트 정수 두 개씩 해석합니다. 그 결과를 심볼 표에서 따로 얻은 함수 주소 및 등록표의 시작·끝과 대조합니다. 소스가 있다는 사실이나 링크의 종료 코드만으로 통과시키지 않습니다.

두 항목이 남은 한 실행에서는 시작 주소가 `0x401000`, 끝 주소가 `0x401020`이었습니다. 첫 항목의 원시 바이트에서 ID는 `0b 00 00 00 00 00 00 00`이고 함수 주소는 `b0 00 40 00 00 00 00 00`입니다. 낮은 자리부터 저장하는 리틀 엔디언으로 각각 해석하면 11과 `0x4000b0`입니다. 다음 항목의 ID는 22이고 함수 주소는 `0x4000e0`입니다. 주소는 해당 실행의 배치 결과이며, 재현 검사는 다른 빌드에서도 함수 심볼과 해당 포인터가 일치하는지 확인합니다.

실습 폴더에서 Python 3과 x86-64 ELF 출력이 가능한 도구로 실행합니다. Windows에서는 Zig의 `cc`와 `ld.lld`를 사용하며, `ar`와 `readelf`는 MSYS2 UCRT64의 GNU binutils를 사용합니다. `--out`을 넣으면 생성되는 ELF, 오브젝트, 맵과 제거 로그를 지정한 새 디렉터리에 남깁니다. 생략 시 임시 디렉터리를 사용합니다. [Zig 공식 다운로드](https://ziglang.org/download/)

```powershell
python -B verify_elf_gc.py --zig zig.exe --out elf-output  # x86-64 ELF를 만들고 결과 파일은 새 폴더에 보관합니다.
readelf -Wr elf-output/builtin.o                         # -r로 재배치 항목을 펼쳐 등록표가 참조하는 함수를 확인합니다.
readelf -x .service_registry elf-output/keep_forced_archive.elf  # -x로 출력 섹션의 실제 바이트를 봅니다.
```

Linux x86-64에서 GCC와 GNU `ld`를 쓸 때의 실행 명령은 `python3 -B verify_elf_gc.py --out elf-output`입니다. 스크립트를 x86-64 Linux에서 실행하면 생성한 프로그램의 종료 상태도 항목 수와 대조합니다. 진입점 `_start`는 x86-64 Linux의 종료 시스템 호출에 항목 수를 전달합니다. 이 페이지에 기록한 6개 비교 결과는 Windows에서 Zig 0.15.2에 포함된 Clang·LLD 20.1.2와 GNU binutils 2.47.20260726을 실행해 얻은 ELF 파일 검사입니다.

## 실제 프로젝트에서 찾을 지점

1. 디버그 빌드와 릴리스 빌드의 컴파일 명령, 링크 명령과 맵을 나란히 비교합니다. 어떤 빌드에서만 `--gc-sections` 또는 링크 시간 최적화(LTO)가 켜지는지, 등록 오브젝트를 직접 넘기는지 라이브러리로 넘기는지부터 확인합니다.
2. 오브젝트에 항목이 없다면 속성·조건부 컴파일·최적화 설정을 봅니다. 오브젝트에 있고 맵에 멤버가 없다면 아카이브 선택을 봅니다. 멤버가 들어왔는데 최종 파일에서 항목이 빠졌다면 와일드카드와 `KEEP()`, 제거된 입력 섹션 로그를 봅니다.
3. 최종 ELF에 항목이 있는 경우 시작·끝 심볼, 항목 간 간격, 필요한 ID와 함수 주소를 확인합니다. 이 단계가 통과하면 보드 이미지 생성이나 다운로드 과정에서 해당 영역이 포함됐는지, 실제 시작 코드가 어느 시점에 등록표를 읽는지 점검합니다. [C 코드가 실행되기까지](C코드가실행되기까지_reset-to-main-and-toolchain.md) · [부팅 코드와 메모리 맵](../../../PostSilicon검증_post-silicon-validation/펌웨어실무_firmware-practice/01-부팅코드와메모리맵_startup-and-linker.md)

## English

Registration tables can disappear at three separate stages: compiler emission, archive member selection, and linker section garbage collection. `used` preserves an object-file definition, while a linker-script `KEEP()` preserves a matching input section that participates in the link. An archive member can be selected with an explicit symbol reference or a targeted `-u` option. A pointer relocation from the retained registry can keep its handler live, but keeping the handler does not create a reference back to the record.

The lab links and inspects six x86-64 ELF files. With both `KEEP()` and `-u addon_handler`, the table contains 32 bytes, IDs 11 and 22, and pointers matching both handler symbols. Keeping the handler with `-u` alone leaves zero table bytes when GC is enabled. The recorded outcomes are from Windows cross-compilation and file inspection with Clang, LLD, and GNU binutils.
