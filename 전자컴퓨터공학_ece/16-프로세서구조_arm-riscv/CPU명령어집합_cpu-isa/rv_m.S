/* RV32IM/RV64IM common M-extension instruction forms; not executed here. */
.text
.globl m_ops
.option norvc
m_ops:
    mul a0,a1,a2
    mulh a0,a1,a2
    mulhsu a0,a1,a2
    mulhu a0,a1,a2
    div a0,a1,a2
    divu a0,a1,a2
    rem a0,a1,a2
    remu a0,a1,a2
    ret
