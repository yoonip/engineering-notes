.syntax unified
.arm
.section .start,"ax"
.global _start
_start:
 cpsid i
 ldr sp,=0x0f02fff0
 mrc p15,0,r4,c1,c0,0
 mrc p15,0,r5,c12,c0,0
 cps #18
 mov r6,sp
 mov r7,lr
 mrs r8,spsr
 ldr r0,=0x0f028060
 stmia r0,{r4-r8}
 ldr sp,=0x0f02c000
 cps #19
 adr r0,vectors
 mcr p15,0,r0,c12,c0,0
 isb
 bic r0,r4,#0x2000
 mcr p15,0,r0,c1,c0,0
 isb
 ldr r0,=__bss_start
 ldr r1,=__bss_end
 mov r2,#0
10:
 cmp r0,r1
 strlo r2,[r0],#4
 blo 10b
 bl measure
 cpsid i
 dsb sy
 mcr p15,0,r4,c1,c0,0
 isb
 mcr p15,0,r5,c12,c0,0
 isb
 cps #18
 mov sp,r6
 mov lr,r7
 msr spsr_cxsf,r8
 ldr r0,=0x0f028078
 mrc p15,0,r1,c1,c0,0
 str r1,[r0]
 mrc p15,0,r1,c12,c0,0
 str r1,[r0,#4]
 str sp,[r0,#8]
 str lr,[r0,#12]
 mrs r1,spsr
 str r1,[r0,#16]
 cps #19
 ldr pc,=0x0f010000
 .ltorg
 .balign 32
vectors:
 b .
 b .
 b .
 b .
 b .
 b .
 b irq
 b .
irq:
 sub lr,lr,#4
 push {r0-r3,r12,lr}
 bl dispatch
 pop {r0-r3,r12,lr}
 subs pc,lr,#0
.section .note.GNU-stack,"",%progbits
