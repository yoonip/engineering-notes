.PHONY: cpu-rom cpu-test
CPU_RTL := cpu/boot_rom.sv cpu/rv_core.sv

cpu-rom:
	$(PY) -B cpu/assemble.py

cpu-test: cpu-rom | build
	$(IV) $(IVFLAGS) -s tb_decode -o build/decode.vvp $(CPU_RTL) cpu/tb_decode.sv
	$(VVP) build/decode.vvp
	$(IV) $(IVFLAGS) -s tb_core -o build/cpu.vvp $(CPU_RTL) cpu/tb_core.sv
	$(VVP) build/cpu.vvp
