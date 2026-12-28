/* Assemble/disassemble only; no system register writes. */
.syntax unified
.thumb
.text
.globl m7_sysreg_words
.thumb_func
m7_sysreg_words:
    mrs r0, xpsr
    mrs r1, msp
    mrs r2, psp
    mrs r3, control
    mrs r4, primask
    mrs r5, basepri
    mrs r6, faultmask
    dmb sy
    dsb sy
    isb sy
    bx lr
