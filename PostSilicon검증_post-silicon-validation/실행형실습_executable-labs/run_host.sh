#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
for cc in gcc clang; do
    "$cc" -std=c11 -Wall -Wextra -Werror -pedantic -O2 -pthread core_lab.c -o "$work/$cc"
    timeout 15 "$work/$cc"
    "$cc" -std=c11 -Wall -Wextra -Werror -pedantic -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -pthread core_lab.c -o "$work/$cc-san"
    timeout 15 "$work/$cc-san"
done
python3 validation_lab.py
for spec in 'armv7a-none-eabi cortex-a9' 'aarch64-none-elf cortex-a72' 'armv7em-none-eabi cortex-m7'; do
    read -r triple cpu <<< "$spec"
    clang --target="$triple" -mcpu="$cpu" -std=c11 -ffreestanding -Wall -Wextra -Werror -O2 -c arm_registers.c -o "$work/$cpu.o"
    echo "PASS cross-compile $triple $cpu"
    readelf -h "$work/$cpu.o" | grep -E 'Class:|Machine:'
done
