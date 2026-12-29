#!/usr/bin/env bash
set -euo pipefail

# Out-of-tree or tinyconfig Linux 6.x build script for nexys_psv_kmod.ko
KDIR="${KDIR:-/lib/modules/$(uname -r)/build}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

make -C "${KDIR}" M="${SCRIPT_DIR}" CONFIG_NEXYS_PSV_KMOD=m modules
