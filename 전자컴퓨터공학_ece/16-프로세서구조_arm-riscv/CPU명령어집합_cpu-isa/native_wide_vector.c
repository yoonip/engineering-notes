/* x86-64 optional SIMD paths; never call a path without supported CPU/OS state. */
#include <immintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
#include <stddef.h>
#include <string.h>
__attribute__((target("avx2"),noinline))
static void add8(uint32_t *out,const uint32_t *a,const uint32_t *b,size_t n) {
    size_t i=0;
    for (;n-i>=8;i+=8) {
        __m256i x=_mm256_loadu_si256((const __m256i_u*)(a+i));
        __m256i y=_mm256_loadu_si256((const __m256i_u*)(b+i));
        _mm256_storeu_si256((__m256i_u*)(out+i),_mm256_add_epi32(x,y));
    }
    for (;i<n;i++) out[i]=a[i]+b[i];
}
__attribute__((target("avx512f"),noinline))
static void add16(uint32_t *out,const uint32_t *a,const uint32_t *b,size_t n) {
    size_t i=0;
    for (;n-i>=16;i+=16) {
        __m512i x=_mm512_loadu_si512((const void*)(a+i));
        __m512i y=_mm512_loadu_si512((const void*)(b+i));
        _mm512_storeu_si512((void*)(out+i),_mm512_add_epi32(x,y));
    }
    if (i<n) {
        __mmask16 k=(__mmask16)((1u<<(n-i))-1u);
        __m512i x=_mm512_maskz_loadu_epi32(k,a+i), y=_mm512_maskz_loadu_epi32(k,b+i);
        _mm512_mask_storeu_epi32(out+i,k,_mm512_add_epi32(x,y));
    }
}
static uint32_t seed=0x12345678u;
static uint32_t rnd(void){seed=1664525u*seed+1013904223u;return seed;}
static void exercise(const char *name,void (*fn)(uint32_t*,const uint32_t*,const uint32_t*,size_t)) {
    uint32_t a[129],b[129],out[131]; unsigned values=0,guards=0;
    for(size_t n=0;n<=129;n++) {
        for(size_t i=0;i<129;i++){a[i]=rnd();b[i]=rnd();}
        for(size_t i=0;i<131;i++)out[i]=0xa5a5a5a5u;
        fn(out+1,a,b,n);
        assert(out[0]==0xa5a5a5a5u);guards++;
        for(size_t i=0;i<n;i++){assert(out[1+i]==(uint32_t)(a[i]+b[i]));values++;}
        for(size_t i=n+1;i<131;i++){assert(out[i]==0xa5a5a5a5u);guards++;}
    }
    printf("PASS %s: lengths=130 active_values=%u guard_values=%u\n",name,values,guards);
}
int main(void) {
    __builtin_cpu_init();
    if(__builtin_cpu_supports("avx2"))exercise("AVX2",add8);else puts("SKIP AVX2");
    if(__builtin_cpu_supports("avx512f"))exercise("AVX512F",add16);else puts("SKIP AVX512F");
    return 0;
}
