#include <stdint.h>
typedef uint32_t vec4u __attribute__((vector_size(16)));
void add4(uint32_t out[4], const uint32_t a[4], const uint32_t b[4]) {
    vec4u x, y, z;
    __builtin_memcpy(&x, a, sizeof x);
    __builtin_memcpy(&y, b, sizeof y);
    z = x + y;
    __builtin_memcpy(out, &z, sizeof z);
}
