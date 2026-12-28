/* Synthetic link-layout exercise, not a board boot image. */
.syntax unified
.thumb
.section .isr_vector,"a",%progbits
.align 7
.word __stack_top
.word reset_handler
.section .text.reset_handler,"ax",%progbits
.thumb_func
.globl reset_handler
reset_handler:
    ldr r0, =__data_load
    ldr r1, =__data_start
    ldr r2, =__data_end
1:  cmp r1,r2
    bhs 2f
    ldr r3,[r0],#4
    str r3,[r1],#4
    b 1b
2:  ldr r1, =__bss_start
    ldr r2, =__bss_end
    movs r3,#0
3:  cmp r1,r2
    bhs 4f
    str r3,[r1],#4
    b 3b
4:  bl demo_main
5:  b 5b
