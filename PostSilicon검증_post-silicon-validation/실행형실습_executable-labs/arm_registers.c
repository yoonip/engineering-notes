/* Compile-only freestanding examples; caller must validate mapped addresses,
 * privileges, memory attributes, ordering and device-specific register rules. */
#include <stdint.h>

uint32_t mmio_read32(uintptr_t address) {
    return *(volatile const uint32_t *)address;
}
void mmio_write32(uintptr_t address, uint32_t value) {
    *(volatile uint32_t *)address = value;
}
/* ARM barriers, not substitutes for DMA mapping or cache maintenance APIs. */
void data_order(void) { __asm__ volatile("dmb sy" ::: "memory"); }
void data_complete(void) { __asm__ volatile("dsb sy" ::: "memory"); }
void instruction_sync(void) { __asm__ volatile("isb" ::: "memory"); }
#if defined(__aarch64__)
uint64_t current_el(void) {
    uint64_t value;
    __asm__ volatile("mrs %0, CurrentEL" : "=r"(value));
    return (value >> 2) & 3u;
}
#elif defined(__ARM_ARCH_PROFILE) && __ARM_ARCH_PROFILE == 'M'
uint32_t exception_number(void) {
    uint32_t value;
    __asm__ volatile("mrs %0, ipsr" : "=r"(value));
    return value & 0x1ffu;
}
#else
uint32_t processor_mode(void) {
    uint32_t value;
    __asm__ volatile("mrs %0, cpsr" : "=r"(value));
    return value & 0x1fu;
}
#endif
