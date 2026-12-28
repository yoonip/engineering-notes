#include <stdint.h>
extern uint32_t consume9(uint32_t,uint32_t,uint32_t,uint32_t,uint32_t,
                         uint32_t,uint32_t,uint32_t,uint32_t);
uint32_t call9(const uint32_t *p) {
    return consume9(p[0],p[1],p[2],p[3],p[4],p[5],p[6],p[7],p[8])+1u;
}
