/* Assemble/disassemble only; most registers require a suitable privileged context. */
.text
.globl a64_sysreg_words
a64_sysreg_words:
    mrs x0, CurrentEL
    mrs x1, ESR_EL1
    mrs x2, ELR_EL1
    mrs x3, SPSR_EL1
    mrs x4, FAR_EL1
    mrs x5, VBAR_EL1
    mrs x6, TTBR0_EL1
    mrs x7, TCR_EL1
    mrs x8, MAIR_EL1
    mrs x9, SCTLR_EL1
    mrs x10, CNTVCT_EL0
    mrs x11, CNTFRQ_EL0
    dmb ish
    dsb ish
    isb
    ret
