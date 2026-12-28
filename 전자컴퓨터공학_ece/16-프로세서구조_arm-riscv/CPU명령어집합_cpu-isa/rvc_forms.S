/* Encoding study only; operands do not describe a runnable program. */
.text
.option rvc
.globl _start
_start:
    c.li a0,7
    c.addi a0,-1
    c.lw a1,12(a0)
    c.sw a1,12(a0)
    c.slli a0,3
    c.beqz a0,done
    c.bnez a1,_start
    c.j done
 done:
    c.nop
