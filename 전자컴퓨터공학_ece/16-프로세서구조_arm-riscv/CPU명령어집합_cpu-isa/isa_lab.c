#include <stdint.h>
#include <stddef.h>
#include <stdatomic.h>

uint32_t add32(uint32_t a, uint32_t b) { return a + b; }
uint32_t sum32(const uint32_t *p, size_t n) {
    uint32_t s = 0;
    for (size_t i = 0; i < n; ++i) s += p[i];
    return s;
}
uint32_t load_u8(const uint8_t *p) { return *p; }
int32_t load_s8(const int8_t *p) { return *p; }
uint32_t rol32(uint32_t x, unsigned n) {
    n &= 31u;
    return (x << n) | (x >> ((32u - n) & 31u));
}
uint32_t choose32(uint32_t a, uint32_t b) { return a < b ? a : b; }
uint32_t fetch_inc(_Atomic uint32_t *p) {
    return atomic_fetch_add_explicit(p, 1u, memory_order_acq_rel);
}
void publish(_Atomic uint32_t *flag) {
    atomic_store_explicit(flag, 1u, memory_order_release);
}
uint32_t observe(const _Atomic uint32_t *flag) {
    return atomic_load_explicit(flag, memory_order_acquire);
}

#ifdef ISA_LAB_TEST
#include <assert.h>
#include <stdio.h>
int main(void) {
    const uint32_t a[] = {1u, UINT32_MAX, 3u};
    const uint8_t u = 0x80u;
    const int8_t s = -128;
    _Atomic uint32_t f = 0;
    assert(add32(UINT32_MAX, 1u) == 0u);
    assert(sum32(a, 3u) == 3u);
    assert(sum32(NULL, 0u) == 0u);
    assert(load_u8(&u) == 128u && load_s8(&s) == -128);
    assert(rol32(0x80000001u, 1u) == 3u);
    assert(rol32(0x12345678u, 0u) == 0x12345678u);
    assert(rol32(1u, 32u) == 1u);
    assert(choose32(7u, 3u) == 3u);
    assert(fetch_inc(&f) == 0u && observe(&f) == 1u);
    publish(&f);
    assert(observe(&f) == 1u);
    puts("PASS: 10 assertion groups (host only)");
    return 0;
}
#endif
