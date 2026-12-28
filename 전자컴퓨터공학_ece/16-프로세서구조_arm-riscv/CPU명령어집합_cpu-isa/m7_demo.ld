/* Synthetic regions for link analysis only; not a hardware memory map. */
ENTRY(reset_handler)
MEMORY {
  DEMO_ROM (rx) : ORIGIN = 0x10000000, LENGTH = 16K
  DEMO_RAM (rw) : ORIGIN = 0x20000000, LENGTH = 8K
}
__stack_top = ORIGIN(DEMO_RAM) + LENGTH(DEMO_RAM);
SECTIONS {
  .isr_vector : { KEEP(*(.isr_vector)) } > DEMO_ROM
  .text : { *(.text*) *(.rodata*) } > DEMO_ROM
  .ARM.exidx : { *(.ARM.exidx*) } > DEMO_ROM
  .data : ALIGN(4) { __data_start = .; *(.data*) . = ALIGN(4); __data_end = .; } > DEMO_RAM AT> DEMO_ROM
  __data_load = LOADADDR(.data);
  .bss (NOLOAD) : ALIGN(4) { __bss_start = .; *(.bss*) *(COMMON) . = ALIGN(4); __bss_end = .; } > DEMO_RAM
  ASSERT(__bss_end + 512 <= __stack_top, "synthetic stack reservation exceeds RAM")
}
