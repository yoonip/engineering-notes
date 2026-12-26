.PHONY: probe
PROBE_SRC := $(OPEN_RTL) emu/probe.sv emu/tb_host.sv
probe: | build
	$(IV) $(IVFLAGS) -DCHECK_INTERNAL_X -s tb_host -o build/probe.vvp $(PROBE_SRC)
	$(VVP) build/probe.vvp > build/probe.log
	$(PY) emu/compare.py build/probe.log
	$(IV) $(IVFLAGS) -DCHECK_INTERNAL_X -s tb_host -Ptb_host.INJECT=1 -o build/probe-bad.vvp $(PROBE_SRC)
	@if $(VVP) build/probe-bad.vvp > build/probe-bad.log 2>&1; then exit 1; fi
	@grep -Fq 'failed=1 first_bad=39' build/probe-bad.log || { cat build/probe-bad.log; exit 1; }
	@echo 'PASS PROBE detected beat 39'
