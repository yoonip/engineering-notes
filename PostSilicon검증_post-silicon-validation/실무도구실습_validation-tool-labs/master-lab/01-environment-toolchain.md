# 01. 환경 구성과 실행 원리 — 실무 검증의 출발점

[목차](README.md)

## 1. 환경부터 증거로 만드는 이유

동일 C 코드라도 CPU ISA, ABI, 최적화, startup, libc, 링커 설정, driver revision이 다르면 실행 결과가 달라진다. 테스트 결과와 소스를 같이 보관한다. 단순히 최신 버전을 쓰기보다 해당 BSP가 지원하는 버전을 정하고 검증한 버전을 고정한다.

~~~mermaid
flowchart LR
  A["Git revision + source"] --> B["Compiler / assembler"]
  B --> L["Linker + linker script / sysroot"]
  L --> E["ELF + map + binary"]
  E --> H["Host / model / target"]
  H --> D["GDB · trace · UART · instrument"]
  D --> R["Evidence + verdict"]
~~~

## 2. Windows / Linux / 전용 장비의 역할

| 환경 | 주 용도 | 주의 |
| --- | --- | --- |
| Windows PowerShell | 호스트 자동화, USB ST-LINK, Vivado GUI/Tcl, 파일 해시, SSH | 설치 PATH와 USB driver, 관리자 권한 확인 |
| Ubuntu native/remote | Linux driver, PCIe, kernel, gcc/clang, device access | 실제 PCIe host와 kernel 권한을 확보 |
| WSL2 | 호스트 C/Python, 일반 build/가상 실행 | PCIe/MMIO가 native host와 같지 않으며 USB 전달 별도 |
| VM / container | 의존성 격리, CI, model | 물리 JTAG/PCIe/PMU 가시성을 당연시하지 않음 |
| 전용 HIL host | 실제 보드와 계측기 | resource lock, 승인된 image, 안전 범위, remote recovery |

~~~powershell
$Names = 'gcc','clang','arm-none-eabi-gcc','openocd','git','python','ssh'
foreach ($Name in $Names) {
    $Cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($Cmd) { "$Name : $($Cmd.Source)" }
    else { "$Name : NOT_FOUND" }
}
Get-Command Get-FileHash
~~~

이 PowerShell 예제는 명령 위치를 읽는다. 설치가 필요하면 해당 공식 배포처 및 정확한 아키텍처를 확인하고 checksum/서명을 검증한다. 다운로드 후 무조건 실행하지 않는다.

~~~bash
# Ubuntu 예시. 설치는 명시적으로 수행할 때만:
sudo apt update
sudo apt install build-essential clang binutils gdb gdb-multiarch \
  make cmake ninja-build git python3 python3-venv
command -v gcc clang readelf objdump gdb
gcc --version
clang --version
uname -m
uname -r
~~~

apt 패키지 이름은 배포판/버전에 따라 다를 수 있다. 실습 소스를 컴파일하기 전에 빌드 환경의 버전, 경로, OS, compiler target을 기록한다.

## 3. toolchain을 구분하는 표

| 빌드 대상 | 대표 명령 | 무엇을 함께 확인하는가 |
| --- | --- | --- |
| 호스트 x86 Linux | gcc / clang | ELF64, x86-64, host libc |
| Cortex-M7 베어메탈 | arm-none-eabi-gcc -mcpu=cortex-m7 -mthumb | vector/startup, linker, float ABI/FPU |
| Zynq Cortex-A9 베어메탈 | arm-none-eabi-gcc -mcpu=cortex-a9 | PS init, BSP, memory map |
| AArch32 Linux | arm-linux-gnueabihf-gcc | target sysroot, ABI, kernel/userland |
| AArch64 Linux | aarch64-linux-gnu-gcc | 64-bit target libraries, feature flags |
| RISC-V | 프로젝트 지정 cross compiler | ISA extension, ABI, platform |
| ESP32 계열 | ESP-IDF에서 지정한 toolchain | 정확한 모델과 Xtensa/RISC-V 여부 |

Cortex-M7/ARMv7-M, Cortex-A9/ARMv7-A, ARMv8-A AArch64는 실행 환경이 다르다. 보드에 맞지 않는 ELF를 GDB로 읽어서 정상 실행이라고 판단하지 않는다. 정확한 도구/라이브러리는 칩·보드 BSP 문서로 결정한다.

## 4. GCC / Clang / Binutils 실전

~~~bash
gcc -E host_models.c -o model.i
gcc -O2 -S host_models.c -o model.s
gcc -O2 -g -c host_models.c -o model.o
gcc model.o -Wl,-Map=model.map -o model
readelf -h model
readelf -l model
readelf -S model
objdump -dr model.o
nm -n model
size model
./model
~~~

- -E는 전처리, -S는 assembly, -c는 object 생성이다. 마지막 link는 심볼 주소 및 section 배치를 정한다.
- readelf의 Program Header는 loader가 로드하는 segment를 보여 주고 Section Header는 분석/링크 구성 정보를 보여 준다.
- nm는 symbol, objdump는 disassembly 및 relocation, addr2line은 디버그 정보가 있을 때 코드 주소를 소스 위치에 대응시킨다.
- host의 동적 링크 ELF에서 실제 runtime 주소는 ASLR 등으로 다를 수 있다. GDB에서 load base 및 mapping을 확인한다.

~~~bash
clang -std=c11 -O1 -g -Wall -Wextra -Werror \
  -fsanitize=address,undefined -fno-omit-frame-pointer host_models.c -o model-san
./model-san
~~~

ASan은 지원 환경의 메모리 접근 오류를, UBSan은 선택된 undefined behavior를 찾는다. sanitizer가 정상이라고 모든 UB/멀티코어 ordering/장치 오류가 없는 것은 아니다. GCC/Clang의 최적화에 따라 재현이 달라지면 코드 UB, race, MMIO accessor, ordering 및 타이밍을 각각 조사한다.

## 5. 링커와 startup 체크리스트

| 항목 | 질문 | 관측 도구 |
| --- | --- | --- |
| reset vector | 첫 실행 주소와 SP가 유효한가? | readelf, map, GDB, CMSIS/BSP |
| .text/.rodata | 실제 load memory가 있는가? | readelf -l -S, linker map |
| .data | flash의 초기값이 RAM으로 복사되는가? | startup 코드, debugger |
| .bss | 0 초기화 범위가 맞는가? | linker symbols, memory inspection |
| stack/heap | overlap/overflow가 없는가? | map, stack watermark, fault |
| alignment | vector/descriptor/buffer 요구 충족? | compiler/ABI, linker, spec |
| runtime | FPU/MPU/MMU/cache 설정이 맞는가? | system register, trace, BSP |

링커 스크립트 예시는 실제 보드 주소를 넣지 않는다. 부팅 이미지의 VMA(실행 주소)와 LMA(로드 주소), vector, entry point, memory region은 문서화된 실제 설계 기준으로 생성한다.

## 6. OpenOCD + GDB / 상용 디버거

~~~mermaid
flowchart LR
  G["GDB: ELF symbols"] --> R["remote protocol"]
  R --> O["OpenOCD or target debug server"]
  O --> P["ST-LINK / J-Link / supported probe"]
  P --> T["SWD / JTAG / target debug module"]
~~~

Nucleo-F767ZI의 예: 설치한 OpenOCD의 scripts 디렉토리에 실제 target/interface 설정이 있고 debug probe가 지원되는지 확인한다.

~~~bash
openocd --version
# 승인된 전용 보드, 호환 cfg 확인 후만:
# openocd -f interface/stlink.cfg -f target/stm32f7x.cfg
# 별도 터미널에서 arm-none-eabi-gdb firmware.elf
~~~

GDB 예: target remote localhost:3333, info registers, bt, x/8i $pc, info files. attach/halt도 타이밍과 watchdog에 영향을 줄 수 있다. load/reset/flash는 별도 절차를 따른다. FT232H는 지원 adapter와 설정을 확인한다. Zynq에서 STM32 target cfg를 사용하지 않는다. AMD XSDB/Vitis, SEGGER J-Link/Ozone, Lauterbach TRACE32 및 Arm Development Studio는 지원 기기·디버그 IP에 따라 대안이 된다. OpenOCD의 Tcl/Telnet/GDB 인터페이스를 노출할 때는 localhost 또는 격리된 lab network를 사용하고 인증 없는 외부 접근을 피한다.

## 7. GDB로 host code부터 익히기

~~~bash
gcc -O0 -g host_models.c -o debug-model
gdb -q ./debug-model
~~~

GDB에서 break main, run, next, info locals, print, backtrace, disassemble, continue를 연습한다. 호스트 모델이므로 타깃 메모리 접근은 없다. watchpoint는 조건 및 수가 target마다 다르며, 최적화된 변수는 optimized out이 될 수 있다.

## 8. 가상 플랫폼과 실제 대상의 차이

QEMU machine help로 지원 모델을 확인한다. Renode는 지원 MCU/SoC 모델과 peripheral을 구성한다. gem5는 microarchitecture/메모리 모델의 연구에 유용하다. U-Boot sandbox는 공통 bootloader software의 logic을 호스트에서 확인할 수 있다. 실제 DDR PHY training, analog SerDes, PMIC rail, target-specific ROM bug, 실제 IRQ timing은 model에서 자동으로 검증되지 않는다.

~~~bash
qemu-system-arm -machine help
qemu-system-aarch64 -machine help
~~~

해당 명령은 도구가 설치된 경우에만 실행한다. 모든 target을 QEMU가 지원한다고 가정하지 않는다.

## 9. 재현 가능한 빌드 체크리스트

source commit, toolchain version/triple, configuration files, linker script, BSP/kernel revision, image/ELF/bitstream SHA256, command line, clean build 여부, target revision, test ID를 기록한다. compiler cache를 쓰는 빌드와 clean build를 구분한다. 재현성 문제는 파일 hash만으로 해결되지 않으며 timestamp/path 등 build nondeterminism의 원인을 조사한다.

공식 자료: [GCC](https://gcc.gnu.org/onlinedocs/), [Clang](https://clang.llvm.org/docs/), [GNU Binutils](https://sourceware.org/binutils/docs/), [OpenOCD/GDB](https://openocd.org/doc-release/html/GDB-and-OpenOCD.html), [OpenOCD commands](https://openocd.org/doc-release/html/General-Commands.html), [QEMU](https://www.qemu.org/docs/master/system/), [Arm GNU Toolchain](https://developer.arm.com/Tools%20and%20Software/GNU%20Toolchain).

실제 수행 범위: [호스트 모델 실행](09-verified-results.md). cross toolchain, GDB/OpenOCD, QEMU 및 실물 장비는 작성 컨테이너에 설치/연결되지 않아 실행하지 않았다.
