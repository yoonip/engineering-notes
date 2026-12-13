ENTRY(_start)
SECTIONS
{
 . = 0x40000000;
 .text : { KEEP(*(.entry)) *(.text*) }
 .rodata : { *(.rodata*) *(.srodata*) }
 .data : { *(.data*) *(.sdata*) }
 .bss : { *(.bss*) *(.sbss*) *(COMMON) }
 ASSERT(. <= 0x40001000, "second-stage application exceeds one page")
}
