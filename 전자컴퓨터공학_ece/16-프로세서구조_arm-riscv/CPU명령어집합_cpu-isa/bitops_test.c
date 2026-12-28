#include <stdint.h>
#include <stdio.h>
#include <assert.h>
unsigned pop32(uint32_t),clz32(uint32_t),ctz32(uint32_t);
uint32_t rol32b(uint32_t,unsigned);
static void check(uint32_t x,unsigned n) {
    unsigned pop=0,lo=32,hi=32; uint32_t r=0;
    for(unsigned k=0;k<32;k++) if((x>>k)&1u) {
        pop++; if(lo==32)lo=k; hi=31-k;
        r|=UINT32_C(1)<<((k+n)%32u);
    }
    assert(pop32(x)==pop && clz32(x)==hi && ctz32(x)==lo && rol32b(x,n)==r);
}
int main(void) {
    for(uint32_t x=0;x<65536u;x++) check(x,x%65u);
    uint32_t s=0x12123456u;
    for(unsigned i=0;i<4096u;i++){s=s*1664525u+1013904223u;check(s,i%65u);}
    puts("PASS bitops: 69632 inputs, 278528 operation comparisons");
    return 0;
}
