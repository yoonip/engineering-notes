#!/usr/bin/env bash
# Reproducible Custom Minimal Linux 6.12 Kernel + uno_psv_kmod.ko Builder (QEMU x86_64/arm64 or HIL SBC)
set -euo pipefail

KERNEL_VER="${KERNEL_VER:-6.12.6}"
ARCH_TARGET="${ARCH_TARGET:-x86_64}"
JOBS="${JOBS:-$(nproc)}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK_DIR="${WORK_DIR:-${SCRIPT_DIR}/../build/linux_build}"

mkdir -p "${WORK_DIR}"
cd "${WORK_DIR}"

if [ ! -d "linux-${KERNEL_VER}" ]; then
    curl -fLO "https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-${KERNEL_VER}.tar.xz"
    tar -xf "linux-${KERNEL_VER}.tar.xz"
fi

cd "linux-${KERNEL_VER}"
make ARCH="${ARCH_TARGET}" tinyconfig
./scripts/kconfig/merge_config.sh -m .config "${SCRIPT_DIR}/configs/uno_psv_tiny.config"
make ARCH="${ARCH_TARGET}" olddefconfig
make ARCH="${ARCH_TARGET}" -j"${JOBS}"

# Build out-of-tree uno_psv_kmod.ko against freshly built custom kernel tree
make -C "${PWD}" M="${SCRIPT_DIR}/drivers/misc" CONFIG_UNO_PSV=m \
    EXTRA_CFLAGS="-I${SCRIPT_DIR}/../firmware/include -I${SCRIPT_DIR}/include" modules

echo "[OK] Built custom Linux ${KERNEL_VER} kernel and ${SCRIPT_DIR}/drivers/misc/uno_psv_kmod.ko"
