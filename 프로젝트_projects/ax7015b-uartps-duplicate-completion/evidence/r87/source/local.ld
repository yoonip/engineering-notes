ENTRY(_start)
SECTIONS {
 . = 0x0f020000;
 .text : { KEEP(*(.start)) *(.text*) *(.rodata*) *(.glue_7*) *(.v4_bx*) }
 __readonly_end = .;
 .data : { *(.data*) *(.drvcfg_sec) *(.sdata*) }
 .bss (NOLOAD) : { . = ALIGN(8); __bss_start = .; *(.bss*) *(.sbss*) *(COMMON) . = ALIGN(8); __bss_end = .; }
 ASSERT(. < 0x0f027000,"firmware footprint")
 /DISCARD/ : { *(.comment*) *(.note*) *(.ARM.exidx*) *(.ARM.extab*) }
}
