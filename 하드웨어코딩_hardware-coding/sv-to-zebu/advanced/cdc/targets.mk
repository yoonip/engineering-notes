.PHONY: cdc cdc-negative
CDC_SRC := cdc/async_fifo.sv
CDC_TB := cdc/tb_fifo.sv
CDC_SEED ?= 17
cdc: | build
	@set -eu; for cfg in "8 2000 2500 174" "4 2000 2000 0" \
	                     "16 2500 2000 372" "8 1999 2501 222"; do \
	  set -- $$cfg; exe="build/cdc-$$1-$$2-$$3-$$4.vvp"; \
	  $(IV) $(IVFLAGS) -s tb_async_fifo -Ptb_async_fifo.DEPTH=$$1 \
	    -Ptb_async_fifo.W_HALF=$$2 -Ptb_async_fifo.R_HALF=$$3 \
	    -Ptb_async_fifo.R_PHASE=$$4 -o "$$exe" $(CDC_SRC) $(CDC_TB); \
	  $(VVP) "$$exe" +SEED=$(CDC_SEED); \
	done

cdc-negative: | build
	@set -eu; for bug in HOLD OVERFLOW; do \
	  stub="build/cdc-$$bug"; \
	  if [ "$$bug" = HOLD ]; then \
	    sed 's/wire pop  = m_valid && m_ready;/wire pop  = m_valid;/' $(CDC_SRC) > "$$stub.sv"; \
	  else \
	    sed 's/wfull <= (wg_next ==/wfull <= (wgray ==/' $(CDC_SRC) > "$$stub.sv"; \
	  fi; \
	  $(IV) $(IVFLAGS) -s tb_async_fifo -o "$$stub.vvp" "$$stub.sv" $(CDC_TB); \
	  if $(VVP) "$$stub.vvp" > "$$stub.log" 2>&1; then echo "undetected $$bug"; exit 1; fi; \
	  grep -q "FATAL: .*CDC $$bug " "$$stub.log" || { cat "$$stub.log"; exit 1; }; \
	  echo "PASS CDC detected $$bug"; \
	done
