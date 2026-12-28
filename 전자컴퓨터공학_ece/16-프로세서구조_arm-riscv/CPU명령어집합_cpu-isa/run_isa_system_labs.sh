#!/usr/bin/env bash
# Native Linux x86-64 user-space labs + assembly-only cross-target samples.
# Run in this directory, with a new output directory argument. Never flashes hardware.
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")" && pwd)
out=${1:?usage: bash run_isa_system_labs.sh NEW_OUTPUT_DIR}
mkdir -- "$out"
out=$(cd -- "$out" && pwd)
cd "$src"
for cmd in gcc clang llvm-objdump readelf sha256sum timeout; do command -v "$cmd" >/dev/null; done
{
  uname -m
  gcc --version | sed -n '1p'
  clang --version | sed -n '1p'
  llvm-objdump --version | sed -n '1,2p'
} > "$out/toolchain.txt"
sha256sum host_vm_lab.c host_cache_lab.c host_pmu_lab.c a64_sysreg_read.S rv_csr_read.S m7_sysreg_read.S > "$out/input_sha256.txt"
for n in host_vm_lab host_cache_lab host_pmu_lab; do
  gcc -std=c11 -O2 -Wall -Wextra -Werror -fsanitize=undefined "$n.c" -o "$out/$n"
  timeout 30 "$out/$n" > "$out/$n.log" 2>&1
done
clang --target=aarch64-none-elf -march=armv8-a -c a64_sysreg_read.S -o "$out/a64_sysreg_read.o"
clang --target=riscv64-none-elf -march=rv64imac_zicsr_zifencei -mabi=lp64 -c rv_csr_read.S -o "$out/rv_csr_read.o"
clang --target=arm-none-eabi -mcpu=cortex-m7 -mthumb -c m7_sysreg_read.S -o "$out/m7_sysreg_read.o"
for n in a64_sysreg_read rv_csr_read m7_sysreg_read; do
  llvm-objdump -d "$out/$n.o" > "$out/$n.dis"
  readelf -h "$out/$n.o" > "$out/$n.elf-header"
done
[ "$(grep -c '^PASS ' "$out/host_vm_lab.log")" -eq 7 ]
[ "$(wc -l < "$out/host_cache_lab.log")" -eq 8 ]
grep -q '^timer workload: iterations=1000000 ' "$out/host_pmu_lab.log"
if grep -q '^PMU count=' "$out/host_pmu_lab.log"; then pmu=MEASURED; else pmu=BLOCKED; fi
printf 'VM=PASS\nCACHE=MEASURED\nTIMER=MEASURED\nPMU=%s\nCROSS_ASSEMBLY=PASS\nPHYSICAL_TARGET=NOT_RUN\n' "$pmu" > "$out/status.txt"
(cd "$out" && find . -maxdepth 1 -type f ! -name output_sha256.txt -print0 | sort -z | xargs -0 sha256sum > output_sha256.txt)
cat "$out/status.txt"
