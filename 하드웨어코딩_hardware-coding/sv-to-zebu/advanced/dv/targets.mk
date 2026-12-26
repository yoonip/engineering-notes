.PHONY: dv dv-negative closure
closure: | build
	$(IV) $(IVFLAGS) -s tb_capture -o build/dv.vvp axi/axi_read_engine.sv dv/tb_capture.sv
	$(VVP) build/dv.vvp +OUT=build/dv.trace
	$(PY) -B dv/closure.py build/dv.trace --negative

dv: closure
	bash dv/run.sh normal

dv-negative: closure
	bash dv/run.sh poison
