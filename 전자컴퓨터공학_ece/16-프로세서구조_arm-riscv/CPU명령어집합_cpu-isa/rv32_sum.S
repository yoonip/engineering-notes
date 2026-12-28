/* Educational RV32I sequence; x10=0x100, x11=4 in the model. */
.section .text
.globl _start
.option norvc
_start:
    addi t0, zero, 0
    addi t1, zero, 0
loop:
    beq  t1, a1, done
    lw   t2, 0(a0)
    add  t0, t0, t2
    addi a0, a0, 4
    addi t1, t1, 1
    jal  zero, loop
done:
    sw   t0, 0(a0)
    addi a0, t0, 0
    ebreak
