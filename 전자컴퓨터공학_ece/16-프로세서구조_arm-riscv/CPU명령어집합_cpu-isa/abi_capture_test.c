#include <stdint.h>
#include <stdio.h>
#include <assert.h>
uint64_t abi_capture(uint64_t *,uint64_t,uint64_t,uint64_t,uint64_t,
                     uint64_t,uint64_t,uint64_t,uint64_t);
int main(void) {
    uint64_t s=UINT64_C(0x123456789abcdef0),in[8],out[8];
    for(unsigned n=0;n<1000;n++) {
        for(unsigned i=0;i<8;i++) {
            s=s*UINT64_C(6364136223846793005)+1;
            in[i]=s;out[i]=0;
        }
        uint64_t align=abi_capture(out,in[0],in[1],in[2],in[3],in[4],in[5],in[6],in[7]);
        assert(align==8);
        for(unsigned i=0;i<8;i++) assert(out[i]==in[i]);
    }
    puts("PASS SysV AMD64: 1000 calls, 8000 argument values, 1000 entry-alignment checks");
    return 0;
}
