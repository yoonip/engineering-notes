#include <riscv_vector.h>
#include <stddef.h>
#include <stdint.h>
void rvv_add(uint32_t *out, const uint32_t *a, const uint32_t *b, size_t n) {
    while (n) {
        size_t vl = __riscv_vsetvl_e32m1(n);
        vuint32m1_t x = __riscv_vle32_v_u32m1(a, vl), y = __riscv_vle32_v_u32m1(b, vl);
        __riscv_vse32_v_u32m1(out, __riscv_vadd_vv_u32m1(x, y, vl), vl);
        a += vl; b += vl; out += vl; n -= vl;
    }
}
