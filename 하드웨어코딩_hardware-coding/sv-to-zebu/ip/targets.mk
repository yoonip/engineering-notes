# Independent simulations. Use WAVES=1 to retain signal transitions.
.PHONY: ip serial fifo arbiter ram pwm satadd uart spi
ip: fifo arbiter ram pwm satadd
serial: uart spi
fifo arbiter ram pwm satadd uart spi: | build
	$(IV) $(IVFLAGS) -s tb_$@ -o build/$@.vvp ip/$@.sv ip/tb_$@.sv
	$(VVP) build/$@.vvp $(if $(filter 1,$(WAVES)),+VCD,)

