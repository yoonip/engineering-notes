# GNU Make Pure-CLI Build System for 28nm Artix-7 (XC7A100T) Post-Silicon Validation Bench
VIVADO      ?= C:/Xilinx/Vivado/2024.1/bin/vivado.bat
OPENOCD     ?= C:/Users/test/AppData/Local/STM32Lab/STEP005/openocd/xpack-openocd-0.12.0-7/bin/openocd.exe
HOST_CC     ?= gcc
HOST_CXX    ?= g++
PORT        ?= COM5

BUILD_DIR   := build
BITSTREAM   := $(BUILD_DIR)/nexys4ddr_psv_top.bit
SLT_BIN     := $(BUILD_DIR)/nexys_slt_engine.exe
KSHIM_BIN   := $(BUILD_DIR)/test_nexys_kmod.exe

.PHONY: all host_tools bitstream program campaign clean

all: host_tools

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

host_tools: $(SLT_BIN) $(KSHIM_BIN)

$(SLT_BIN): host_cpp_slt/nexys_slt_engine.cpp | $(BUILD_DIR)
	$(HOST_CXX) -std=c++17 -O3 -static -Wall -Wextra -Werror $< -o $@

$(KSHIM_BIN): linux_kernel/kshim/test_nexys_kmod.c linux_kernel/drivers/misc/nexys_psv_kmod.c linux_kernel/include/uapi/linux/nexys_psv.h | $(BUILD_DIR)
	$(HOST_CC) -std=gnu11 -O2 -static -Wall -Wextra -Werror -Ilinux_kernel/include -Ilinux_kernel/kshim $< -o $@

bitstream:
	"$(VIVADO)" -mode batch -nojournal -nolog -notrace -source scripts/build_bitstream.tcl

program: $(BITSTREAM)
	"$(VIVADO)" -mode batch -nojournal -nolog -notrace -source scripts/program_and_jtag_audit.tcl

clean:
	rm -rf $(BUILD_DIR)
