/* Read-only CPUID and XCR0 probe; no privileged register writes. */
#include <cpuid.h>
#include <stdint.h>
#include <stdio.h>
static uint64_t xgetbv0(void) {
    unsigned a, d;
    __asm__ volatile("xgetbv" : "=a"(a), "=d"(d) : "c"(0u));
    return ((uint64_t)d << 32) | a;
}
int main(void) {
    unsigned a, b, c, d;
    unsigned max = __get_cpuid_max(0, NULL);
    if (max < 1 || !__get_cpuid(1, &a, &b, &c, &d)) return 1;
    unsigned sse2 = (d >> 26) & 1u;
    unsigned xsave = (c >> 26) & 1u, osxsave = (c >> 27) & 1u, avx = (c >> 28) & 1u;
    uint64_t xcr0 = (xsave && osxsave) ? xgetbv0() : 0;
    unsigned avx_ok = avx && xsave && osxsave && (xcr0 & 6u) == 6u;
    unsigned avx2 = 0, avx512f = 0;
    if (max >= 7) {
        __cpuid_count(7, 0, a, b, c, d);
        avx2 = (b >> 5) & 1u;
        avx512f = (b >> 16) & 1u;
    }
    printf("SSE2=%u XSAVE=%u OSXSAVE=%u AVX=%u\n", sse2,xsave,osxsave,avx);
    printf("XCR0=0x%llx AVX_usable=%u\n", (unsigned long long)xcr0,avx_ok);
    printf("AVX2=%u AVX2_usable=%u\n", avx2,avx2 && avx_ok);
    printf("AVX512F=%u AVX512F_state_usable=%u\n",avx512f,avx512f && avx_ok && (xcr0 & 0xe6u) == 0xe6u);
    return 0;
}
