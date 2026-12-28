#include <stdint.h>
extern uint32_t sample;
uint32_t *address_sample(void) { return &sample; }
uint32_t read_sample(void) { return sample; }
