# Run from soc/. The controller and both backends see the same generated blocks.
IO_SRC := $(shell cat periph/io.f)
IO_EXAMPLES := $(addprefix ../systemverilog/rtl/,gray.sv lanes.sv matcher.sv pipeline.sv population.sv priority.sv saturate.sv)
build/io_patterns.sv: periph/patterns.py $(IO_EXAMPLES)
	$(PY) periph/patterns.py

.PHONY: periph-test periph-synth
periph-test: $(IO_SRC) periph/tb_io.sv
	$(IV) -g2012 -Wall -s tb_io -o build/io.vvp -f periph/io.f periph/tb_io.sv
	$(VVP) build/io.vvp $(if $(filter 1,$(WAVES)),+VCD,)
	@if $(VVP) build/io.vvp +CORRUPT >build/io-bad.log 2>&1; then echo "undetected SPI wire inversion"; exit 1; fi
	@grep -Fq 'IO_MISMATCH addr=00001314 wr=0 got=000000c3 expected=0000003c err=0' build/io-bad.log || { cat build/io-bad.log; exit 1; }
	@echo 'PASS IO caught inverted MISO 3c -> c3'

periph-synth: $(IO_SRC) periph/io.ys
	$(YOSYS) -ql build/io-synth.log -p "script periph/io.ys; hierarchy -check -top io_hub; proc; opt; check -assert; stat"
