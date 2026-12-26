.PHONY: ecc
ecc: | build
	$(PY) ras/reference.py
	$(IV) $(IVFLAGS) -s tb_ecc64 -o build/ecc64.vvp ras/ecc64.sv ras/tb_ecc64.sv
	$(VVP) build/ecc64.vvp
	$(IV) $(IVFLAGS) -s tb_ecc_bank -o build/ecc_bank.vvp ras/ecc64.sv ras/ecc_bank.sv ras/tb_ecc_bank.sv
	$(VVP) build/ecc_bank.vvp $(if $(filter 1,$(WAVES)),+VCD,)
