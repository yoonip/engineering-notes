#!/usr/bin/env bash
# Native C, cross builds, and synthetic ELF analysis. No board programming.
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
out=${1:?usage: bash run_isa_core_labs.sh NEW_OUTPUT_DIR}
mkdir -- "$out"
out=$(cd -- "$out" && pwd)
cd "$src"
for c in gcc clang llvm-objdump readelf size python3 timeout sha256sum; do command -v "$c" >/dev/null; done
{ uname -m; gcc --version | sed -n '1p'; clang --version | sed -n '1p'; } > "$out/tools.txt"
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined abi_capture_test.c abi_capture.S -o "$out/abi_capture"
timeout 20 "$out/abi_capture" > "$out/abi_capture.log"
gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined bitops.c bitops_test.c -o "$out/bitops_test"
timeout 20 "$out/bitops_test" > "$out/bitops.log"
for t in x86 a64 a9 m7 rv32 rv64; do
  case $t in
    x86) f=(--target=x86_64-none-elf);;
    a64) f=(--target=aarch64-none-elf -march=armv8-a);;
    a9) f=(--target=arm-none-eabi -mcpu=cortex-a9 -marm);;
    m7) f=(--target=arm-none-eabi -mcpu=cortex-m7 -mthumb);;
    rv32) f=(--target=riscv32-none-elf -march=rv32imac -mabi=ilp32);;
    rv64) f=(--target=riscv64-none-elf -march=rv64imac -mabi=lp64);;
  esac
  clang "${f[@]}" -O2 -ffreestanding -fno-optimize-sibling-calls -c abi_cross.c -o "$out/abi_$t.o"
  llvm-objdump -dr "$out/abi_$t.o" > "$out/abi_$t.dis"
done
for t in x86base x86pop a64 m7 rv64base rv64zbb; do
  case $t in
    x86base) f=(--target=x86_64-none-elf -march=x86-64);;
    x86pop) f=(--target=x86_64-none-elf -mpopcnt -mbmi -mlzcnt);;
    a64) f=(--target=aarch64-none-elf -march=armv8-a);;
    m7) f=(--target=arm-none-eabi -mcpu=cortex-m7 -mthumb);;
    rv64base) f=(--target=riscv64-none-elf -march=rv64imac -mabi=lp64);;
    rv64zbb) f=(--target=riscv64-none-elf -march=rv64imac_zbb -mabi=lp64);;
  esac
  clang "${f[@]}" -O2 -ffreestanding -c bitops.c -o "$out/bitops_$t.o"
  llvm-objdump -dr "$out/bitops_$t.o" > "$out/bitops_$t.dis"
  size -A "$out/bitops_$t.o" > "$out/bitops_$t.size"
done
clang --target=riscv32-none-elf -march=rv32imac -mabi=ilp32 -nostdlib -fuse-ld=lld -Wl,-Ttext=0,-e,_start,--no-relax rvc_forms.S -o "$out/rvc_forms.elf"
llvm-objdump -d "$out/rvc_forms.elf" > "$out/rvc_forms.dis"
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb -c m7_demo_start.S -o "$out/m7_demo_start.o"
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb -O2 -ffreestanding -fno-unwind-tables -fno-asynchronous-unwind-tables -c m7_demo_main.c -o "$out/m7_demo_main.o"
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb -nostdlib -fuse-ld=lld -Wl,-T,m7_demo.ld,-Map,"$out/m7_demo.map" "$out/m7_demo_start.o" "$out/m7_demo_main.o" -o "$out/m7_demo.elf"
readelf -h -l -SW -sW -x .isr_vector -x .data "$out/m7_demo.elf" > "$out/m7_demo_readelf.txt"
llvm-objdump -d "$out/m7_demo.elf" > "$out/m7_demo.dis"
python3 check_m7_elf.py "$out/m7_demo.elf" > "$out/m7_elf_checks.json"
printf 'NATIVE_ABI=PASS\nNATIVE_BITOPS=PASS\nABI_CROSS_BUILD=PASS\nBITOPS_CROSS_BUILD=PASS\nRVC_LINK=PASS\nM7_ELF_STRUCTURE=PASS\nRTL_SIMULATION=NOT_RUN\nPHYSICAL_TARGET=NOT_RUN\n' > "$out/status.txt"
sha256sum abi_capture.S abi_capture_test.c abi_cross.c bitops.c bitops_test.c rvc_forms.S m7_demo_start.S m7_demo_main.c m7_demo.ld check_m7_elf.py run_isa_core_labs.sh > "$out/input_sha256.txt"
(cd "$out" && find . -maxdepth 1 -type f ! -name output_sha256.txt -print0 | sort -z | xargs -0 sha256sum > output_sha256.txt)
cat "$out/status.txt"
