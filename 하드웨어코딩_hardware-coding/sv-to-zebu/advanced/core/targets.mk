.PHONY: epoch
epoch: | build
	$(IV) $(IVFLAGS) -s tb_epoch -o build/epoch.vvp $(OPEN_RTL) core/tb_epoch.sv
	$(VVP) build/epoch.vvp
	@if $(VVP) build/epoch.vvp +STALE >build/epoch-bad.log 2>&1; then exit 1; fi
	@grep -Fq 'STALE_DATA id=0 expected=2000 got=1000 fault=0' build/epoch-bad.log || { cat build/epoch-bad.log; exit 1; }
	@echo 'DETECTED stale response despite clean protocol status'
