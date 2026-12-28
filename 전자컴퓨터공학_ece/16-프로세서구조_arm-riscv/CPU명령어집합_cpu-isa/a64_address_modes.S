/* Assembly-only examples. Memory operands require valid caller-provided buffers. */
.text
.globl addr_forms
addr_forms:
    ldr w2,[x0,#12]
    ldur w3,[x0,#-4]
    ldr w4,[x0,w1,uxtw #2]
    ldr w5,[x0],#4
    ldr w6,[x0,#4]!
    ldrb w7,[x0]
    ldrsb x8,[x0]
    ldrh w9,[x0]
    ldrsh w10,[x0]
    ldrsw x11,[x0]
    ldp x12,x13,[x0]
    stp x12,x13,[x0,#16]
    ret
