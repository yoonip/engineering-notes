#include <stdint.h>
unsigned pop32(uint32_t x) { return (unsigned)__builtin_popcount(x); }
unsigned clz32(uint32_t x) { return x?(unsigned)__builtin_clz(x):32u; }
unsigned ctz32(uint32_t x) { return x?(unsigned)__builtin_ctz(x):32u; }
uint32_t rol32b(uint32_t x,unsigned n) {
    n &= 31u;
    return (x<<n)|(x>>((32u-n)&31u));
}
