SHELL := /bin/bash
.DEFAULT_GOAL := help
PY ?= python3
IV ?= iverilog
IVFLAGS ?= -g2012 -Wall
VVP ?= vvp
YOSYS ?= yosys
SEED ?= 17
.PHONY: help
help:
	@echo "make boot | open | synth | browser | verilate | uvm | review"
build:
	mkdir -p build
include cpu/targets.mk
include periph/targets.mk
include dv/targets.mk
SYS_SRC := $(shell cat rtl/system.f)
build/design.f: periph/io.f rtl/system.f $(IO_SRC) $(SYS_SRC) | build
	cat periph/io.f rtl/system.f > $@

.PHONY: boot sweep board-check models open synth browser verilate review
boot: build/design.f tb/tb_soc.sv
	$(IV) $(IVFLAGS) -s tb_soc -o build/system.vvp -f build/design.f tb/tb_soc.sv
	$(VVP) build/system.vvp +TRACE
	$(PY) tools/audit.py
sweep: boot
	@set -e; for p in 4 8 10; do $(VVP) build/system.vvp +PERIOD=$$p; done
	$(VVP) build/system.vvp +CONTEND
board-check: build/design.f
	bash emu/flow.sh check
	$(PY) emu/compare.py --self-test
models:
	$(PY) -B ../advanced/coherence/directory.py
	$(PY) -B ../advanced/tools/ownership.py
open: cpu-test periph-test sweep board-check models
synth: build/design.f emu/soc_board.sv
	$(PY) tools/netlist.py --yosys "$(YOSYS)"
browser: synth
	$(PY) tools/pack_board.py
verilate: build/design.f dv/soc_uvm.sv
	$(PY) tools/run_uvm.py $(UVM_ARGS)
review: open browser

.PHONY: reader
reader: build/design.f
	$(PY) tools/source.py
