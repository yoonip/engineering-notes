SHELL := /bin/bash
.DEFAULT_GOAL := help
IV ?= iverilog
VVP ?= vvp
IVFLAGS ?= -g2012 -Wall
PY ?= python3
YOSYS ?= yosys
SEED ?= 17
export SEED
.PHONY: help open faults plan integrated matrix formal synth timing review
help:
	@echo "make open | faults | plan | axi | cdc | integrated | matrix | closure"
	@echo "make formal synth    (Yosys)     make dv    (VCS)"
	@echo "make probe | epoch | timing | ownership | ecc | power | coherence | review"
build:
	mkdir -p build
include axi/targets.mk
include cdc/targets.mk
include dv/targets.mk

OPEN_RTL := core/burst_plan.sv axi/axi_read_engine.sv cdc/async_fifo.sv core/read_path.sv
include emu/targets.mk
include core/targets.mk
include coherence/targets.mk
include power/targets.mk
include ras/targets.mk
.PHONY: ownership
ownership:
	$(PY) tools/ownership.py
open: ownership ecc power coherence epoch probe plan axi cdc integrated closure
faults: axi-negative cdc-negative
plan: | build
	$(IV) $(IVFLAGS) -s tb_plan -o build/plan.vvp core/burst_plan.sv core/tb_plan.sv
	$(VVP) build/plan.vvp
integrated: | build
	$(IV) $(IVFLAGS) -s tb_system -o build/path.vvp $(OPEN_RTL) core/tb_system.sv
	$(VVP) build/path.vvp +MODE=1 +PERIOD=5 +VCD
matrix: | build
	$(PY) tools/matrix.py --iv "$(IV)" --vvp "$(VVP)"
formal: | build
	$(PY) tools/prove.py --yosys "$(YOSYS)"
synth: | build
	$(YOSYS) -ql build/synth.log scripts/generic.ys
	$(PY) tools/resources.py build/generic.json
timing:
	$(PY) tools/timing.py
review: open faults matrix formal synth timing
