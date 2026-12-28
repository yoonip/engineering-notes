#include <stdint.h>
volatile uint32_t initialized = UINT32_C(0x12345678);
volatile uint32_t result;
void demo_main(void) { result = initialized + 1u; }
