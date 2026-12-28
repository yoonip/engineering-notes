/* x86-64 native arithmetic flags and IEEE binary32 host experiment. */
#include <assert.h>
#include <fenv.h>
#include <float.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#if !defined(__x86_64__) || !defined(__GNUC__)
#error This lab requires x86-64 GCC-compatible inline assembly
#endif
struct flags { unsigned r, cf, of, sf, zf; };
static struct flags op8(unsigned a, unsigned b, int sub) {
    uint8_t r = (uint8_t)a, y = (uint8_t)b;
    unsigned cf, of, sf, zf;
    if (sub)
        __asm__ volatile("subb %5,%0" : "+q"(r), "=@ccc"(cf), "=@cco"(of), "=@ccs"(sf), "=@ccz"(zf) : "q"(y));
    else
        __asm__ volatile("addb %5,%0" : "+q"(r), "=@ccc"(cf), "=@cco"(of), "=@ccs"(sf), "=@ccz"(zf) : "q"(y));
    return (struct flags){r, cf, of, sf, zf};
}
static int signed8(unsigned x) { return x < 128u ? (int)x : (int)x - 256; }
static void check_flags(void) {
    for (int sub = 0; sub <= 1; ++sub) {
        for (unsigned a = 0; a < 256; ++a) for (unsigned b = 0; b < 256; ++b) {
            struct flags f = op8(a, b, sub);
            unsigned r = (sub ? a-b : a+b) & 255u;
            int s = sub ? signed8(a)-signed8(b) : signed8(a)+signed8(b);
            unsigned cf = sub ? a < b : a+b > 255u;
            assert(f.r == r && f.cf == cf && f.of == (unsigned)(s < -128 || s > 127)
                   && f.sf == (r >> 7) && f.zf == (r == 0));
        }
        printf("PASS native %s8: 65536 operand pairs, result/CF/OF/SF/ZF\n", sub ? "SUB" : "ADD");
    }
}
static uint32_t bits(float x) { uint32_t u; memcpy(&u, &x, sizeof u); return u; }
static void check_fp(void) {
    assert(sizeof(float) == 4 && FLT_RADIX == 2 && FLT_MANT_DIG == 24 && FLT_MAX_EXP == 128);
    assert(bits(1.0f) == UINT32_C(0x3f800000));
    volatile float a = 0x1p24f, b = 1.0f;
    const int modes[] = {FE_TONEAREST, FE_UPWARD, FE_DOWNWARD, FE_TOWARDZERO};
    const char *names[] = {"nearest", "upward", "downward", "towardzero"};
    const uint32_t expect[] = {0x4b800000u, 0x4b800001u, 0x4b800000u, 0x4b800000u};
    for (unsigned i = 0; i < 4; ++i) {
        assert(fesetround(modes[i]) == 0);
        volatile float r = a + b;
        printf("round %-10s bits=0x%08x\n", names[i], (unsigned)bits(r));
        assert(bits(r) == expect[i]);
    }
    assert(fesetround(FE_TONEAREST) == 0);
    volatile float x = 0x1.000002p0f, y = 0x1.fffffcp-1f, z = -1.0f;
    volatile float prod = x*y;
    volatile float separate = prod+z;
    float fused = fmaf(x,y,z);
    printf("separate=0x%08x fused=0x%08x\n", (unsigned)bits(separate), (unsigned)bits(fused));
    assert(bits(separate) == 0u && bits(fused) == 0xa8800000u);
    puts("PASS binary32 rounding and fused semantics");
}
int main(void) { check_flags(); check_fp(); return 0; }
