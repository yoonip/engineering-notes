/* QEMU lm3s6965evb: 256 KiB flash, 64 KiB SRAM. No STM32 layout assumed. */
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
        /* 14 remaining architectural exception vectors. */
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
        LONG(DefaultHandler | 1); LONG(DefaultHandler | 1);
    } > FLASH

    .text : ALIGN(4) { *(.text .text.*) *(.rodata .rodata.*) } > FLASH
    .ARM.extab : { *(.ARM.extab* .gnu.linkonce.armextab.*) } > FLASH
    .ARM.exidx : { *(.ARM.exidx* .gnu.linkonce.armexidx.*) } > FLASH
    .data : ALIGN(4) { *(.data .data.*) } > RAM AT> FLASH
    .bss (NOLOAD) : ALIGN(4) { *(.bss .bss.*) *(COMMON) } > RAM

    /DISCARD/ : { *(.eh_frame .eh_frame.*) *(.comment) }
}
/* This deliberately tiny startup does not initialize .data or .bss. */
ASSERT(SIZEOF(.data) == 0, "nonempty .data requires startup initialization")
ASSERT(SIZEOF(.bss) == 0, "nonempty .bss requires startup initialization")
