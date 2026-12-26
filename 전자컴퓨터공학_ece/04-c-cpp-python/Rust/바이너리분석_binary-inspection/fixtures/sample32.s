/* Linked ELF32 fixture. Only inspect the output; no need to execute it. */
.section .text
.global _start
_start:
    nop
.section .data
    .long 0x12345678
.section .bss
    .skip 64
.section .note.GNU-stack,"",@progbits
