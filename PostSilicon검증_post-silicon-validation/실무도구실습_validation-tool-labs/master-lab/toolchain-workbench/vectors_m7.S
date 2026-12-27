/* Minimal educational exception vectors. No actual device IRQ table. */
.syntax unified
.thumb
.section .isr_vector,"a",%progbits
.balign 128
.global vectors
vectors:
.word __stack_top
.word reset_handler
.rept 14
.word default_handler
.endr
