/* Synthetic Cortex-M7 link-only image: never flash or execute on a board. */
#include <stdint.h>
extern uint32_t __data_load, __data_start, __data_end, __bss_start, __bss_end;
volatile uint32_t initialized = UINT32_C(0x12345678);
volatile uint32_t zeroed;
void reset_handler(void) {
    /* Linker symbols represent address boundaries, not C object arrays. */
    uintptr_t src=(uintptr_t)&__data_load;
    uintptr_t dst=(uintptr_t)&__data_start;
    while(dst<(uintptr_t)&__data_end) {
        *(volatile uint32_t *)dst=*(const uint32_t *)src;
        dst+=sizeof(uint32_t); src+=sizeof(uint32_t);
    }
    for(dst=(uintptr_t)&__bss_start;dst<(uintptr_t)&__bss_end;dst+=sizeof(uint32_t))
        *(volatile uint32_t *)dst=0;
    zeroed=initialized^UINT32_C(0xffffffff);
    for(;;) { __asm__ volatile("nop"); }
}
void default_handler(void) { for(;;) { __asm__ volatile("nop"); } }
