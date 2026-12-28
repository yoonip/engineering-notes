/* SysV AMD64 only: out points to eight uint64_t words. */
.text
.globl abi_capture
.type abi_capture,@function
abi_capture:
    movq %rsi,0(%rdi)
    movq %rdx,8(%rdi)
    movq %rcx,16(%rdi)
    movq %r8,24(%rdi)
    movq %r9,32(%rdi)
    movq 8(%rsp),%rax
    movq %rax,40(%rdi)
    movq 16(%rsp),%rax
    movq %rax,48(%rdi)
    movq 24(%rsp),%rax
    movq %rax,56(%rdi)
    movq %rsp,%rax
    andl $15,%eax
    ret
.size abi_capture,.-abi_capture
.section .note.GNU-stack,"",@progbits
