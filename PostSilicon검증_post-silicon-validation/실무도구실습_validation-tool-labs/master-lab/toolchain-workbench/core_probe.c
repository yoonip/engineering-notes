/* Freestanding object for cross-compilation and disassembly only. */
#include <stdint.h>
uint32_t fold_words(const uint32_t *p, unsigned n) {
    uint32_t x=UINT32_C(0x12345678);
    for (unsigned i=0;i<n;++i) {
        x=(x<<5)|(x>>27);
        x^=p[i];
    }
    return x;
}
