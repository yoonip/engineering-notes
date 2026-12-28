#include <assert.h>
#include <stdint.h>
#include <stdio.h>
void add4(uint32_t out[4], const uint32_t a[4], const uint32_t b[4]);
static uint32_t rng = UINT32_C(0x7a1b9c3d);
static uint32_t next(void) { rng = rng*UINT32_C(1664525)+UINT32_C(1013904223); return rng; }
int main(void) {
    uint32_t a[4] = {0, UINT32_MAX, 0x80000000u, 7}, b[4] = {1, 1, 0x80000000u, 9};
    uint32_t out[6];
    for (unsigned n = 0; n < 10001u; ++n) {
        if (n) for (unsigned i = 0; i < 4; ++i) { a[i] = next(); b[i] = next(); }
        out[0] = 0xa5a5a5a5u; out[5] = 0x5a5a5a5au;
        add4(out+1,a,b);
        for (unsigned i = 0; i < 4; ++i) assert(out[i+1] == (uint32_t)(a[i]+b[i]));
        assert(out[0] == 0xa5a5a5a5u && out[5] == 0x5a5a5a5au);
    }
    puts("PASS native vector add: 10001 vectors / 40004 lanes / 20002 guard checks");
    return 0;
}
