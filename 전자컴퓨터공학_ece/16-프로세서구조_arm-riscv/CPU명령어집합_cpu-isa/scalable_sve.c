#include <arm_sve.h>
#include <stddef.h>
#include <stdint.h>
void sve_add(uint32_t *out, const uint32_t *a, const uint32_t *b, size_t n) {
    for (size_t i = 0; i < n; i += svcntw()) {
        svbool_t p = svwhilelt_b32(i, n);
        svuint32_t x = svld1_u32(p, a+i), y = svld1_u32(p, b+i);
        svst1_u32(p, out+i, svadd_u32_x(p, x, y));
    }
}
