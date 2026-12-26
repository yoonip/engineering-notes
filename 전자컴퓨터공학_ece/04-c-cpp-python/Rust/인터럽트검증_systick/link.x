/* QEMU lm3s6965evb memory layout only; not a physical board deployment. */
MEMORY
{
    FLASH (rx) : ORIGIN = 0x00000000, LENGTH = 256K
    RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 64K
}
ENTRY(Reset)
SECTIONS
{
    .vector_table ORIGIN(FLASH) : ALIGN(4)
    {
        LONG(ORIGIN(RAM) + LENGTH(RAM));
        LONG(Reset | 1);
        /* Exceptions 2–14, then SysTick (exception 15). */
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); KEEP(*(.systick_vector))
    } > FLASH
    .text : ALIGN(4) { *(.text .text.*) *(.rodata .rodata.*) } > FLASH
    .ARM.extab : { *(.ARM.extab* .gnu.linkonce.armextab.*) } > FLASH
    .ARM.exidx : { *(.ARM.exidx* .gnu.linkonce.armexidx.*) } > FLASH
    .data : ALIGN(4)
    {
        __data_start = .;
        *(.data .data.*);
        . = ALIGN(4);
        __data_end = .;
    } > RAM AT> FLASH
    __data_load = LOADADDR(.data);
    .bss (NOLOAD) : ALIGN(4)
    {
        __bss_start = .;
        *(.bss .bss.*) *(COMMON);
        . = ALIGN(4);
        __bss_end = .;
    } > RAM
    /DISCARD/ : { *(.eh_frame .eh_frame.*) *(.comment) }
}
ASSERT(SIZEOF(.data) == 0, "this minimal startup has no initialized RAM data")
ASSERT(SIZEOF(.bss) >= 4, "fixture must contain the atomic ISR counter")
ASSERT((__data_load & 3) == 0, "word-aligned data load address required")
ASSERT(__bss_end <= ORIGIN(RAM) + LENGTH(RAM) - 4096, "reserve at least 4 KiB for stack")

ASSERT(SIZEOF(.vector_table) == 64, "exactly sixteen core vector words required")
