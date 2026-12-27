/* Synthetic addresses for link inspection ONLY. Not a real board memory map. */
ENTRY(reset_handler)
MEMORY {
  ROM (rx) : ORIGIN = 0x10000000, LENGTH = 64K
  RAM (rw) : ORIGIN = 0x30000000, LENGTH = 16K
}
__stack_top = ORIGIN(RAM) + LENGTH(RAM);
SECTIONS {
  .isr_vector : { KEEP(*(.isr_vector)) } > ROM
  .text : { *(.text*) *(.rodata*) } > ROM
  .ARM.exidx : { *(.ARM.exidx*) } > ROM
  .data : ALIGN(4) {
    __data_start = .; *(.data*) . = ALIGN(4); __data_end = .;
  } > RAM AT > ROM
  __data_load = LOADADDR(.data);
  .bss (NOLOAD) : ALIGN(4) {
    __bss_start = .; *(.bss*) *(COMMON) . = ALIGN(4); __bss_end = .;
  } > RAM
  ASSERT(__bss_end <= __stack_top - 1024, "insufficient synthetic stack reserve")
}
