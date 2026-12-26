# GNU Make CLI Build, Flash & Verification System (Zero Arduino IDE)
# Target Silicon: Microchip ATmega328P (16.000 MHz, Arduino Uno Rev3)

AVR_TC_BIN  ?= $(AVR_GCC_BIN)
AVR_CC      := $(if $(AVR_TC_BIN),$(AVR_TC_BIN)/,)avr-gcc
AVR_OBJCOPY := $(if $(AVR_TC_BIN),$(AVR_TC_BIN)/,)avr-objcopy
AVR_OBJDUMP := $(if $(AVR_TC_BIN),$(AVR_TC_BIN)/,)avr-objdump
AVR_SIZE    := $(if $(AVR_TC_BIN),$(AVR_TC_BIN)/,)avr-size
AVR_NM      := $(if $(AVR_TC_BIN),$(AVR_TC_BIN)/,)avr-nm
AVR_READELF := $(if $(AVR_TC_BIN),$(AVR_TC_BIN)/,)avr-readelf
AVRDUDE     ?= avrdude
AVRDUDE_CONF ?=

HOST_CXX    ?= g++
HOST_CC     ?= gcc

PORT        ?= COM4
BAUD        ?= 115200
MCU         := atmega328p
F_CPU       := 16000000UL

BUILD_DIR   := build
FW_ELF      := $(BUILD_DIR)/uno_psv_fw.elf
FW_HEX      := $(BUILD_DIR)/uno_psv_fw.hex
FW_LST      := $(BUILD_DIR)/uno_psv_fw.lst
FW_MAP      := $(BUILD_DIR)/uno_psv_fw.map

FW_CFLAGS   := -mmcu=$(MCU) -DF_CPU=$(F_CPU) -Os -g3 -gdwarf-4 -std=gnu11 \
               -Wall -Wextra -Werror -ffunction-sections -fdata-sections \
               -Ifirmware/include
FW_LDFLAGS  := -mmcu=$(MCU) -T firmware/linker/atmega328p_psv.ld \
               -Wl,-Tdata,0x800120 -Wl,--gc-sections -Wl,-Map,$(FW_MAP)

FW_SRCS_C   := firmware/src/main.c \
               firmware/src/watchdog_blackbox.c \
               firmware/src/silicon_id_bist.c \
               firmware/src/metrology_timing.c \
               firmware/src/shmoo_characterization.c \
               firmware/src/full_die_peripherals.c
FW_SRCS_S   := firmware/src/startup_capture.S

SLT_BIN     := $(BUILD_DIR)/uno_slt_engine.exe
KSHIM_BIN   := $(BUILD_DIR)/test_kmod_live_and_fuzz.exe

.PHONY: all firmware host_slt kshim flash audit clean

all: firmware

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

firmware: $(FW_HEX) $(FW_LST)

$(FW_ELF): $(FW_SRCS_S) $(FW_SRCS_C) firmware/linker/atmega328p_psv.ld | $(BUILD_DIR)
	$(AVR_CC) $(FW_CFLAGS) $(FW_SRCS_S) $(FW_SRCS_C) $(FW_LDFLAGS) -o $@
	$(AVR_SIZE) --format=avr --mcu=$(MCU) $@

$(FW_HEX): $(FW_ELF)
	$(AVR_OBJCOPY) -O ihex -R .eeprom -R .fuse -R .lock -R .signature $< $@

$(FW_LST): $(FW_ELF)
	$(AVR_OBJDUMP) -h -S $< > $@
	$(AVR_NM) -n $< > $(BUILD_DIR)/uno_psv_fw.sym
	$(AVR_READELF) -S -l $< > $(BUILD_DIR)/uno_psv_fw.readelf

flash: $(FW_HEX)
	$(AVRDUDE) $(if $(AVRDUDE_CONF),-C $(AVRDUDE_CONF),) -c arduino -p $(MCU) -P $(PORT) -b $(BAUD) -U flash:w:$(FW_HEX):i

host_slt: $(SLT_BIN)

$(SLT_BIN): host_cpp_slt/uno_slt_engine.cpp firmware/include/psv_proto.h | $(BUILD_DIR)
	$(HOST_CXX) -std=c++17 -O3 -static -Wall -Wextra -Werror -Ifirmware/include $< -o $@

kshim: $(KSHIM_BIN)

$(KSHIM_BIN): linux_kernel/kshim/test_kmod_live_and_fuzz.c linux_kernel/drivers/misc/uno_psv_kmod.c | $(BUILD_DIR)
	$(HOST_CC) -std=gnu11 -O2 -Wall -Wextra -Werror -Ifirmware/include -Ilinux_kernel/include -Ilinux_kernel/kshim $< -o $@

clean:
	rm -rf $(BUILD_DIR)
