/* A64 compare and flags examples; not a standalone executable. */
.text
.globl add_flags
add_flags:
    adds w0,w0,w1
    cset w1,cs
    cset w2,vs
    cset w3,eq
    ret
.globl unsigned_min
unsigned_min:
    cmp w0,w1
    csel w0,w0,w1,lo
    ret
.globl signed_min
signed_min:
    cmp w0,w1
    csel w0,w0,w1,lt
    ret
