# 01. 컴파일러, 바이너리, JTAG, 부팅 — 처음부터 실패 위치 찾기

[실습실 목차](README.md) · [전체 도구 목록](../검증도구와실행환경_validation-toolchain.md)

## 1. 소스가 실행되기까지 무엇이 일어나는가

하드웨어가 정상이어도 컴파일러 옵션, 잘못된 ABI, 링크 주소, 초기화가 틀리면 프로그램은 실행되지 않는다. Post-Silicon 엔지니어는 소스 코드를 읽는 것에 그치지 않고 실제 ELF가 무엇을 담고 어느 주소에서 실행되는지 확인한다.

~~~mermaid
flowchart LR
  C["C / 헤더"] --> PP["전처리"]
  PP --> ASM["컴파일 / assembly"]
  ASM --> O["assembler / .o"]
  O --> L["linker / .elf + map"]
  L --> BOOT["loader / flash / RAM"]
  BOOT --> CPU["CPU PC · SP · instruction"]
  CPU --> G["GDB / JTAG / UART evidence"]
~~~

| 단계 | 도구 | 실무 질문 |
| --- | --- | --- |
| 전처리 | gcc -E, clang -E | #define, 조건부 컴파일이 의도와 일치하는가? |
| 컴파일 | gcc -S, clang -S | volatile access가 의도한 명령이 되었는가? |
| 어셈블 | gcc -c, GNU as | relocation이 남아 있는 object인가? |
| 링크 | GNU ld, LLVM lld | entry, vector, stack, .data/.bss가 맞는가? |
| ELF 검사 | readelf, objdump, nm, size | ARM인지 x86인지, load address 및 심볼이 맞는가? |
| 디버그 | GDB, OpenOCD, XSDB | 실제 PC와 fault address는 어디인가? |

## 2. GCC와 Clang을 제대로 사용하기

GCC와 Clang은 C/C++ 컴파일러 계열이다. 서로 다른 컴파일러에서 같은 테스트를 실행하면 UB(정의되지 않은 동작), 잘못된 정수 폭 가정, 경고를 발견하는 데 도움이 된다. 결과가 다르다고 즉시 실리콘 버그로 결론 내리지는 않는다.

~~~bash
gcc -E dma_oracle.c -o preprocessed.i
gcc -S -O2 dma_oracle.c -o oracle.s
gcc -c -O2 -g dma_oracle.c -o oracle.o
gcc oracle.o -Wl,-Map=oracle.map -o oracle
clang -std=c11 -O0 -g -Wall -Wextra -Wconversion dma_oracle.c -o oracle-debug
readelf -h -l -S oracle
objdump -dr oracle.o
nm -n oracle
size oracle
~~~

-E: 전처리 결과, -S: 어셈블리, -c: 재배치 가능한 오브젝트. -g: 디버그 정보, -O0: 분석을 위한 최적화 최소화, -O2: 실제 릴리스와 가까운 최적화. -Werror는 경고를 에러로 취급한다. 링커 map으로 어떤 심볼이 어느 주소에 위치했는지 확인한다. 실제 .elf의 architecture, program headers, section headers, map을 모두 비교한다.

### 크로스 컴파일러 선택

| 환경 | 예시 | 주의 |
| --- | --- | --- |
| x86-64 Linux 호스트 | gcc, clang | 호스트 테스트용 |
| STM32 Cortex-M7 베어메탈 | arm-none-eabi-gcc -mcpu=cortex-m7 -mthumb | startup, CMSIS, linker script, 보드별 ABI/FPU 설정 |
| Zynq-7000 Cortex-A9 베어메탈 | arm-none-eabi-gcc -mcpu=cortex-a9 | 보드 초기화, PS 설정, BSP |
| Zynq-7000 32-bit Linux | arm-linux-gnueabihf-gcc | target sysroot 및 libc 호환 |
| AArch64 Linux | aarch64-linux-gnu-gcc | 64-bit OS ABI, 해당 CPU 기능 |

~~~bash
# 실제 프로젝트에서 제공한 startup, linker.ld, BSP가 있다는 전제의 예.
# main.c 단독 빌드만으로 실제 부팅 가능한 펌웨어가 되지는 않는다.
arm-none-eabi-gcc -mcpu=cortex-m7 -mthumb -ffreestanding -c main.c -o main.o
arm-none-eabi-readelf -h main.o
arm-none-eabi-objdump -d main.o
~~~

실제 펌웨어에서는 vector table의 첫 SP와 reset handler, VTOR 설정, .data의 LMA/VMA, .bss 초기화, 클록/외부 메모리 초기화를 확인한다. MMU가 없는 MCU와 MMU가 있는 Linux SoC는 주소 체계가 다르다.

## 3. 실제 장치 레지스터를 다루는 C의 의미

아래는 레지스터 접근을 설명하는 **가상의 레지스터 모델**이다. 실제 STM32/Zynq 주소나 bitfield가 아니다. SRAM으로 된 mock 레지스터로만 실행하거나, 실장에서는 사양에 맞는 CMSIS/커널 accessor로 교체해야 한다.

~~~c
#include <stdint.h>
#include <stdbool.h>
#define READY (UINT32_C(1) << 0)
#define ERROR (UINT32_C(1) << 1)

/* bounded polling: 무한 루프 대신 최대 반복 횟수를 제한 */
bool wait_ready(volatile const uint32_t *status, unsigned max_polls)
{
    while (max_polls--) {
        uint32_t s = *status;
        if (s & ERROR) return false;
        if (s & READY) return true;
    }
    return false;
}
~~~

이 코드는 오류 우선 판정을 보여 준다. 반복 수는 시간이 아니다. 실제 timeout은 monotonic timer 또는 하드웨어 timer로 구현하고 scheduler/power 상태를 고려한다. volatile은 컴파일러가 메모리 접근을 생략하거나 합치는 일부 최적화를 방지하지만, 원자성, 타 코어의 가시성, DMA coherency, 하드웨어 순서를 보장하지 않는다. Arm의 DMB/DSB/ISB는 목적이 다르며 무조건 삽입하지 않는다. Linux 커널은 __iomem 포인터, readl/writel 및 DMA API를 사용하고 MMIO의 endianness와 barrier 요구를 확인한다.

**W1C(Write One to Clear)** 레지스터는 쓰기 1에 해당하는 오류 bit를 지운다. 단순 read-modify-write로 다른 이벤트까지 지울 수 있다. 읽기 자체가 clear-on-read인 레지스터도 있다. 데이터시트에서 RO/RW/W1C/RC, reserved bit, access width, reset value를 먼저 확인한다.

## 4. OpenOCD, GDB, JTAG, SWD를 구분하기

JTAG/SWD는 전송 인터페이스, ST-LINK/J-Link/FTDI는 전기적 프로브, OpenOCD는 지원 타깃과 통신하는 서버, GDB는 디버거다. OpenOCD를 설치했다는 사실만으로 특정 프로브와 칩을 제어할 수 있는 것은 아니다.

~~~mermaid
flowchart LR
  D["GDB: symbols / break / registers"] --> R["remote GDB protocol"]
  R --> O["OpenOCD"]
  O --> P["USB debug probe"]
  P --> T["SWD or JTAG"]
  T --> M["Debug Access Port / TAP / CPU"]
~~~

### Nucleo-F767ZI 예: 실제 장치에서 확인할 순서

1. USB가 전원 전용 포트가 아닌 ST-LINK 연결인지, board revision, debug jumpers를 확인한다.
2. Linux의 lsusb, lsusb -t, Windows의 Device Manager 또는 Get-PnpDevice를 사용해 프로브를 식별한다.
3. 설치한 OpenOCD의 scripts/interface와 scripts/target에 대상 cfg가 있는지 확인한다. 운영 중인 장비에 연결하면 halt/reset 등의 영향이 생길 수 있으므로 전용 보드만 사용한다.
4. UART 로그와 GDB의 PC/SP를 함께 기록한다. 타깃 전압과 GND, 리셋 상태 및 debug authorization을 확인한다.

~~~bash
openocd --version
# 해당 배포판의 구성 파일 존재 및 타깃 호환성을 확인한 뒤 실행
openocd -f interface/stlink.cfg -f target/stm32f7x.cfg
# 별도 터미널, 정확히 같은 빌드의 ELF:
arm-none-eabi-gdb firmware.elf
~~~

~~~gdb
target remote localhost:3333
info registers
bt
x/8i $pc
info files
detach
quit
~~~

연결/attach 자체가 실행 상태를 바꿀 수 있다. reset halt, load, flash erase/write, register write는 별도 승인 후 실행한다. GDB는 firmware.elf의 심볼과 실제 Flash 이미지가 같은 버전일 때 주소를 제대로 해석한다. Cortex-M HardFault 진단에서는 exception stack frame, CFSR/HFSR, fault address validity, PC/LR을 CMSIS/기술 문서와 비교한다. 디버거가 halt하면 watchdog, timing, IRQ 동작에 영향을 줄 수 있다.

### 무엇부터 의심할까

| 관측 | 첫 가설 | 다음 비교 |
| --- | --- | --- |
| 프로브가 USB에서 없음 | 케이블/전원/드라이버 | USB port, 다른 데이터 케이블, 공식 프로브 도구 |
| 프로브는 있으나 target ID 없음 | SWD/JTAG 배선, VTref, reset, 설정 | pinout, target cfg, 허용된 속도 |
| PC가 reset handler 근처에서 멈춤 | startup, clock, 초기 메모리 | map, disassembly, fault register |
| UART가 깨짐 | baud, clock, voltage level | scope/logic analyzer, 설정 |
| 최적화 수준에 따라 실패 | UB, timing, race, ordering | sanitizer, disassembly, 실제 타깃 계측 |

## 5. BootROM부터 Linux까지

~~~mermaid
flowchart TD
  P["Power / reset / boot straps"] --> R["BootROM"]
  R --> F["FSBL / SPL / early init (platform-specific)"]
  F --> U["U-Boot / UEFI / other loader"]
  U --> K["Kernel + DT/ACPI + initramfs"]
  K --> A["RootFS / init / driver / application"]
~~~

Zynq-7000의 FSBL은 PS 설정 및 초기화, 지원 흐름에서 PL 이미지 적재, 다음 실행 단계 전달에 관여할 수 있다. 다른 SoC에서는 SPL, TF-A, UEFI 등 단계가 달라진다. BootROM이 외부 UART를 출력한다는 보장도 없다.

~~~bash
# Linux에서 장치/파일 확인; 이미지 쓰기 없음
lsblk -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS
file BOOT.BIN
sha256sum BOOT.BIN
# 해당 도구 및 파일 형식이 맞을 때
dumpimage -l image.ub
dtc -I dtb -O dts system.dtb > decoded.dts
~~~

U-Boot 프롬프트에서 version, bdinfo, help, help bootflow 등 지원 기능을 확인한다. printenv의 주소·비밀정보는 공개하지 않는다. bootflow scan은 구성에 따라 자동 부팅할 수도 있으므로 무조건 안전한 조회 명령으로 취급하지 않는다. saveenv, sf erase/write, mmc write, bootm 등은 장치와 저장 영역에 영향을 줄 수 있다.

### 실물 없이 U-Boot 일반 로직 확인

공식 U-Boot sandbox는 호스트에서 공통 코드의 테스트를 가능하게 한다. 소스와 해당 릴리스의 빌드 의존성을 준비한 환경의 예:

~~~bash
git clone https://source.denx.de/u-boot/u-boot.git
cd u-boot
# 필요한 release tag / commit으로 고정
make sandbox_defconfig
make -j2
./u-boot
~~~

sandbox가 구동되면 지원 명령의 help를 확인한다. 실제 DDR training, boot strap, Zynq PS 초기화, 전기적 특성을 검증한 것은 아니다.

## 6. 실무 결과물 작성

- 발생 조건: board rev, boot media, strap, reset type, firmware commit, ELF/bitstream hash, UART baud.
- 최초 실패 시점: 최초 PC/exception, 첫 로그, 예상 로그와 차이.
- 가설: 이미지 생성 오류 / 전원·클록·리셋 / firmware 초기화 / 메모리 / OS handoff.
- 검증: 하나의 변수만 바꾼 A/B 시험. 정상 기준 및 실패 재현을 각각 남긴다.
- 대응: 재현 스크립트, 최소 로그, register readback(읽기 안전 확인), 알려진 정상 이미지, 롤백 계획.

## 공식 자료와 범위

[GCC](https://gcc.gnu.org/onlinedocs/) · [LLVM/Clang](https://clang.llvm.org/docs/) · [GNU Binutils](https://sourceware.org/binutils/docs/) · [OpenOCD 프로젝트 구성](https://openocd.org/doc/html/OpenOCD-Project-Setup.html) · [GDB 연동](https://openocd.org/doc/html/GDB-and-OpenOCD.html) · [U-Boot sandbox](https://docs.u-boot.org/en/latest/arch/sandbox/sandbox.html) · [bootflow](https://docs.u-boot.org/en/latest/usage/cmd/bootflow.html) · [CMSIS](https://arm-software.github.io/CMSIS_6/latest/General/index.html).

실행이 확인된 C/Python 소스는 [목차의 실행 검증 기록](README.md#실제-수행한-검증-기록)에 한정된다. 이 문서의 추가 보드/부트/디버그 명령은 적용 예시이며 실물 실행 기록이 아니다.
