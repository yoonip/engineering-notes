SHELL := /bin/bash
.DEFAULT_GOAL := help
IV ?= iverilog
VVP ?= vvp
PY ?= python3
SEED ?= 17
export SEED
PERIOD ?= 4
WAIT_CYCLES ?= 1
IVFLAGS ?= -g2012 -Wall
.PHONY: help smoke intro model negative apb axi board sweep verify-sv uvm open stream fault
help:
	@echo "make smoke | intro | model | negative | apb | axi | board | sweep"
	@echo "With VCS: make verify-sv | uvm | sv-advanced | uvm-patterns | uvm-ral"
	@echo 'make open | ip | serial | sv-examples | stream | fault | bridge | emu-check'
build:
	mkdir -p build
smoke: intro negative model apb axi board
intro: | build
	$(IV) $(IVFLAGS) -s tb_tick -Ptb_tick.PERIOD=$(PERIOD) -o build/tick.vvp labs/intro/tick.sv labs/intro/tb_tick.sv
	$(VVP) build/tick.vvp +VCD
negative: | build
	$(IV) $(IVFLAGS) -s tb_tick -o build/negative.vvp labs/intro/tick.sv labs/intro/tb_tick.sv
	@if $(VVP) build/negative.vvp +BAD_EXPECT > build/negative.txt 2>&1; then echo "FAIL negative passed"; exit 1; fi
	@grep -q 'tick check=4' build/negative.txt || { cat build/negative.txt; exit 1; }
	@echo "PASS NEGATIVE caught injected check=4"
model: | build
	$(IV) $(IVFLAGS) -s transactions -o build/model.vvp labs/intro/transactions.sv
	$(VVP) build/model.vvp +SEED=$(SEED)
apb: | build
	$(IV) $(IVFLAGS) -s tb_apb -Ptb_apb.WAIT_CYCLES=$(WAIT_CYCLES) -o build/apb.vvp labs/apb/apb_regs.sv labs/apb/tb_apb.sv
	$(VVP) build/apb.vvp +VCD
axi: | build
	$(IV) $(IVFLAGS) -s tb_axi -o build/axi.vvp labs/axi/axi_lite_regs.sv labs/axi/tb_axi.sv
	$(VVP) build/axi.vvp +VCD
board: | build
	$(CC) -std=c11 -Wall -Wextra -Werror -O2 labs/board/regs.c -o build/regs
	./build/regs
sweep:
	@for period in 1 3 4 7; do $(MAKE) intro PERIOD=$$period || exit 1; done
	@for delay in 0 1 3; do $(MAKE) apb WAIT_CYCLES=$$delay || exit 1; done
verify-sv:
	bash labs/uvm/run.sh sv
uvm:
	bash labs/uvm/run.sh
include ip/targets.mk
include systemverilog/targets.mk
include uvm/targets.mk

open: smoke ip serial sv-examples stream fault bridge
stream: | build
	$(IV) $(IVFLAGS) -s tb_filter -o build/filter.vvp stream/window_filter.sv stream/tb_filter.sv
	$(VVP) build/filter.vvp +GAP=0
	$(VVP) build/filter.vvp +GAP=2
fault: | build
	$(IV) $(IVFLAGS) -s tb_fault -o build/fault.vvp checks/tb_fault.sv
	$(VVP) build/fault.vvp
.PHONY: emu-check
emu-check:
	$(PY) emulation/compare.py --self-test
.PHONY: bridge
bridge: | build
	$(IV) $(IVFLAGS) -s tb_bridge -o build/bridge.vvp labs/apb/apb_regs.sv emulation/tb_bridge.sv
	@set -o pipefail; $(VVP) build/bridge.vvp | tee build/bridge.log
