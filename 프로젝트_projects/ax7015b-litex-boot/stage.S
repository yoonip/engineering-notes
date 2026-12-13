.section .entry,"ax",@progbits
.globl _start
_start:
    li sp, 0x40008000
    call run
1:  j 1b
