.PHONY: power power-negative
POWER_SRC := power/power_ctrl.sv
POWER_TB := power/tb_power.sv
power: power-negative | build
	$(IV) $(IVFLAGS) -s tb_power -o build/power.vvp $(POWER_SRC) $(POWER_TB)
	$(VVP) build/power.vvp

power-negative: | build
	@set -eu; for bug in EARLY_CLOCK EARLY_CLAMP; do \
	  stub="build/power-$$bug"; \
	  if [ "$$bug" = EARLY_CLOCK ]; then \
	    sed 's/RAMP: done = power_good;/RAMP: done = !fault;/' $(POWER_SRC) > "$$stub.sv"; \
	  else \
	    sed 's/DRAIN: done = drained;/DRAIN: done = !fault;/' $(POWER_SRC) > "$$stub.sv"; \
	  fi; \
	  $(IV) $(IVFLAGS) -s tb_power -o "$$stub.vvp" "$$stub.sv" $(POWER_TB); \
	  if $(VVP) "$$stub.vvp" > "$$stub.log" 2>&1; then echo "undetected $$bug"; exit 1; fi; \
	  grep -q "FATAL: .*POWER $$bug " "$$stub.log" || { cat "$$stub.log"; exit 1; }; \
	  echo "PASS POWER detected $$bug"; \
	done
