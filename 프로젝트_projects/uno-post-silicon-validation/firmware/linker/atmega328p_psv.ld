/*
 * Custom GNU LD Linker Script for ATmega328P Post-Silicon Validation Firmware
 * Derived from GNU Binutils avr5 linker script with strict physical ATmega328P bounds:
 *   - Application Flash: 0x000000 .. 0x007DFF (31.5 KiB; 0x7E00..0x7FFF reserved for Optiboot)
 *   - Internal SRAM:     0x800100 .. 0x8008FF (2,048 B physical Data Space 0x0100..0x08FF)
 *   - Fixed .noinit_blackbox at 0x800100 (32 B, never touched by crt __do_copy_data / __do_clear_bss)
 *   - Dedicated 512 B .march_arena for non-destructive 4,096-bit March C- SRAM BIST
 */

OUTPUT_FORMAT("elf32-avr", "elf32-avr", "elf32-avr")
OUTPUT_ARCH(avr:5)

MEMORY
{
  text      (rx)   : ORIGIN = 0x000000, LENGTH = 0x7E00
  blackbox  (rw!x) : ORIGIN = 0x800100, LENGTH = 0x0020
  data      (rw!x) : ORIGIN = 0x800120, LENGTH = 0x07E0
  eeprom    (rw!x) : ORIGIN = 0x810000, LENGTH = 1024
  fuse      (rw!x) : ORIGIN = 0x820000, LENGTH = 3
  lock      (rw!x) : ORIGIN = 0x830000, LENGTH = 1
  signature (rw!x) : ORIGIN = 0x840000, LENGTH = 3
}

PROVIDE(__stack = 0x08FF);

SECTIONS
{
  .text :
  {
    *(.vectors)
    KEEP(*(.vectors))
    *(.progmem.gcc*)
    . = ALIGN(2);
    __trampolines_start = .;
    *(.trampolines)
    *(.trampolines*)
    __trampolines_end = .;
    *libprintf_flt.a:*(.progmem.data)
    *libc.a:*(.progmem.data)
    *(.progmem*)
    . = ALIGN(2);
    *(.jumptables)
    *(.jumptables*)
    *(.lowtext)
    *(.lowtext*)
    __ctors_start = .;
    *(.ctors)
    __ctors_end = .;
    __dtors_start = .;
    *(.dtors)
    __dtors_end = .;
    KEEP(SORT(*)(.ctors))
    KEEP(SORT(*)(.dtors))

    *(.init0)
    KEEP(*(.init0))
    *(.init1)
    KEEP(*(.init1))
    *(.init2)
    KEEP(*(.init2))
    *(.init3)
    KEEP(*(.init3))
    *(.init4)
    KEEP(*(.init4))
    *(.init5)
    KEEP(*(.init5))
    *(.init6)
    KEEP(*(.init6))
    *(.init7)
    KEEP(*(.init7))
    *(.init8)
    KEEP(*(.init8))
    *(.init9)
    KEEP(*(.init9))

    *(.text)
    . = ALIGN(2);
    *(.text.*)
    . = ALIGN(2);

    *(.fini9)
    KEEP(*(.fini9))
    *(.fini8)
    KEEP(*(.fini8))
    *(.fini7)
    KEEP(*(.fini7))
    *(.fini6)
    KEEP(*(.fini6))
    *(.fini5)
    KEEP(*(.fini5))
    *(.fini4)
    KEEP(*(.fini4))
    *(.fini3)
    KEEP(*(.fini3))
    *(.fini2)
    KEEP(*(.fini2))
    *(.fini1)
    KEEP(*(.fini1))
    *(.fini0)
    KEEP(*(.fini0))
    _etext = .;
  } > text

  /* Persistent Post-Mortem Blackbox at fixed physical SRAM 0x0100..0x011F */
  .noinit_blackbox 0x800100 (NOLOAD) :
  {
    PROVIDE(__blackbox_start = .);
    KEEP(*(.noinit_blackbox))
    PROVIDE(__blackbox_end = .);
  } > blackbox

  .data 0x800120 :
  {
    PROVIDE(__data_start = .);
    *(.data)
    *(.data*)
    *(.gnu.linkonce.d*)
    *(.rodata)
    *(.rodata*)
    *(.gnu.linkonce.r*)
    . = ALIGN(2);
    _edata = .;
    PROVIDE(__data_end = .);
  } > data AT> text

  .bss ADDR(.data) + SIZEOF(.data) (NOLOAD) : AT(ADDR(.bss))
  {
    PROVIDE(__bss_start = .);
    *(.bss)
    *(.bss*)
    *(COMMON)
    PROVIDE(__bss_end = .);
  } > data

  __data_load_start = LOADADDR(.data);
  __data_load_end = __data_load_start + SIZEOF(.data);

  .march_arena ADDR(.bss) + SIZEOF(.bss) (NOLOAD) : AT(ADDR(.march_arena))
  {
    . = ALIGN(2);
    PROVIDE(__march_arena_start = .);
    KEEP(*(.march_arena))
    PROVIDE(__march_arena_end = .);
  } > data

  .noinit ADDR(.march_arena) + SIZEOF(.march_arena) (NOLOAD) : AT(ADDR(.noinit))
  {
    PROVIDE(__noinit_start = .);
    *(.noinit*)
    PROVIDE(__noinit_end = .);
    _end = .;
    PROVIDE(__heap_start = .);
  } > data

  .eeprom :
  {
    KEEP(*(.eeprom*))
    __eeprom_end = .;
  } > eeprom

  .fuse :
  {
    KEEP(*(.fuse))
    KEEP(*(.lfuse))
    KEEP(*(.hfuse))
    KEEP(*(.efuse))
  } > fuse

  .lock :
  {
    KEEP(*(.lock*))
  } > lock

  .signature :
  {
    KEEP(*(.signature*))
  } > signature

  /* DWARF debugging sections for avr-addr2line & avr-gdb */
  .stab 0 : { *(.stab) }
  .stabstr 0 : { *(.stabstr) }
  .comment 0 : { *(.comment) }
  .debug_aranges  0 : { *(.debug_aranges) }
  .debug_pubnames 0 : { *(.debug_pubnames) }
  .debug_info     0 : { *(.debug_info .gnu.linkonce.wi.*) }
  .debug_abbrev   0 : { *(.debug_abbrev) }
  .debug_line     0 : { *(.debug_line .debug_line.* .debug_line_end) }
  .debug_frame    0 : { *(.debug_frame) }
  .debug_str      0 : { *(.debug_str) }
  .debug_loc      0 : { *(.debug_loc) }
  .debug_macinfo  0 : { *(.debug_macinfo) }
  .debug_pubtypes 0 : { *(.debug_pubtypes) }
  .debug_ranges   0 : { *(.debug_ranges) }
  .debug_macro    0 : { *(.debug_macro) }
}
