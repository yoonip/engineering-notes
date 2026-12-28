/* Assemble/disassemble only; CSR access depends on implemented privilege/extension. */
.text
.globl rv_csr_words
.option norvc
rv_csr_words:
    csrr a0, mstatus
    csrr a1, mcause
    csrr a2, mepc
    csrr a3, mtval
    csrr a4, mtvec
    csrr a5, sstatus
    csrr a6, scause
    csrr a7, sepc
    csrr t0, stval
    csrr t1, satp
    fence rw,rw
    fence.i
    ret
