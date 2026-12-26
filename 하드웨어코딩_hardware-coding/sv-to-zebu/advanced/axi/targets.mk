# Each top has its own binary so the positive and negative checks can run in parallel.
.PHONY: axi axi-negative
AXI_RTL := axi/axi_read_engine.sv
axi: | build
	$(IV) $(IVFLAGS) -s tb_axi_engine -o build/axi_engine.vvp $(AXI_RTL) axi/tb_axi_engine.sv
	$(VVP) build/axi_engine.vvp +SEED=$(SEED) $(if $(filter 1,$(WAVES)),+VCD,)
axi-negative: | build
	$(IV) $(IVFLAGS) -s tb_axi_faults -o build/axi_faults.vvp $(AXI_RTL) axi/tb_axi_faults.sv
	$(VVP) build/axi_faults.vvp
	$(IV) $(IVFLAGS) -s tb_axi_engine -o build/axi_corrupt.vvp $(AXI_RTL) axi/tb_axi_engine.sv
	@if $(VVP) build/axi_corrupt.vvp +SEED=17 +CORRUPT >build/axi_corrupt.log 2>&1; then \
		echo "FAIL injected error escaped"; exit 1; fi
	@grep -Fq 'ORDER_MISMATCH cmd=4 beat=0' build/axi_corrupt.log || { cat build/axi_corrupt.log; exit 1; }
	@echo 'PASS AXI_NEGATIVE caught cmd=4 beat=0'
