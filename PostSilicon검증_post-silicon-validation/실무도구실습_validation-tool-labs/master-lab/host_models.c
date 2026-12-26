/* Executable HOST_MODEL exercises: no physical registers or device access. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define READY UINT32_C(1)
#define ERR UINT32_C(2)
#define CAP 8u
static unsigned checks, fails;
#define CHECK(x) do { ++checks; if (!(x)) { ++fails; printf("FAIL line=%d %s\n", __LINE__, #x); } } while (0)

static uint32_t load_le(const uint8_t b[4]) {
    return (uint32_t)b[0] | (uint32_t)b[1]<<8 | (uint32_t)b[2]<<16 | (uint32_t)b[3]<<24;
}
static void store_le(uint8_t b[4], uint32_t v) {
    for (unsigned i=0;i<4;i++) b[i]=(uint8_t)(v>>(8*i));
}
/* Only the modeled W1C bits can be cleared; this is not real MMIO. */
static uint32_t w1c(uint32_t old, uint32_t written, uint32_t mask) {
    return old & ~(written & mask);
}
enum result { OK, DEVICE_ERROR, TIMEOUT };
static enum result poll_model(const uint32_t *seq, size_t n, size_t max) {
    for (size_t i=0;i<n && i<max;i++) {
        if (seq[i]&ERR) return DEVICE_ERROR;
        if (seq[i]&READY) return OK;
    }
    return TIMEOUT;
}
/* Range validation without overflow: [offset, offset+length) inside window. */
static bool range_ok(size_t offset, size_t length, size_t window) {
    return length != 0 && offset <= window && length <= window-offset;
}
/* Single-threaded ring model: no atomics, IRQs, DMA barriers or actual hardware. */
struct ring { uint32_t data[CAP]; size_t head, tail, count; };
static bool push(struct ring *r,uint32_t v) {
    if (r->count == CAP) return false;
    r->data[r->tail]=v; r->tail=(r->tail+1)%CAP; ++r->count; return true;
}
static bool pop(struct ring *r,uint32_t *v) {
    if (!r->count) return false;
    *v=r->data[r->head]; r->head=(r->head+1)%CAP; --r->count; return true;
}
static uint32_t crc32(const uint8_t *p,size_t n) {
    uint32_t crc=UINT32_MAX;
    for(size_t i=0;i<n;i++) {
        crc^=p[i];
        for(unsigned k=0;k<8;k++) crc=(crc>>1)^((crc&1)?UINT32_C(0xedb88320):0u);
    }
    return ~crc;
}
static uint8_t pattern(size_t i,uint32_t seed) {
    uint32_t x=(uint32_t)i*UINT32_C(2654435761)^seed;
    x^=x>>16; x*=UINT32_C(0x85ebca6b); x^=x>>13;
    return (uint8_t)x;
}
/* A modeled transfer: guard bytes, data comparison, seed per transaction. */
static void transfer_test(size_t n,uint32_t seed) {
    enum { GUARD=16 };
    uint8_t *buf=malloc(n+2*GUARD), *src=malloc(n);
    if (!buf || !src) { free(buf); free(src); CHECK(false); return; }
    memset(buf,0xa7,n+2*GUARD);
    for(size_t i=0;i<n;i++) src[i]=pattern(i,seed);
    memcpy(buf+GUARD,src,n); /* mock only */
    CHECK(memcmp(buf+GUARD,src,n)==0);
    CHECK(crc32(buf+GUARD,n)==crc32(src,n));
    for(size_t i=0;i<GUARD;i++) { CHECK(buf[i]==0xa7); CHECK(buf[GUARD+n+i]==0xa7); }
    buf[GUARD+n-1]^=1;
    CHECK(memcmp(buf+GUARD,src,n)!=0);
    CHECK(crc32(buf+GUARD,n)!=crc32(src,n));
    free(src); free(buf);
}
int main(void) {
    uint8_t b[4]; store_le(b,UINT32_C(0x1234abcd));
    CHECK(b[0]==0xcd && b[3]==0x12); CHECK(load_le(b)==UINT32_C(0x1234abcd));
    CHECK(w1c(0x83,0x01,0x03)==0x82); CHECK(w1c(0x83,0x80,0x03)==0x83);
    CHECK(w1c(0x83,0x03,0x03)==0x80);
    const uint32_t a[]={0,0,READY}, e[]={0,READY|ERR}, z[]={0,0};
    CHECK(poll_model(a,3,3)==OK); CHECK(poll_model(a,3,2)==TIMEOUT);
    CHECK(poll_model(e,2,2)==DEVICE_ERROR); CHECK(poll_model(z,2,2)==TIMEOUT);
    CHECK(poll_model(a,3,0)==TIMEOUT);
    CHECK(range_ok(4095,1,4096)); CHECK(!range_ok(4096,1,4096));
    CHECK(!range_ok(SIZE_MAX,2,4096)); CHECK(!range_ok(0,0,4096));
    CHECK(!range_ok(1,SIZE_MAX,SIZE_MAX));
    struct ring r={0}; uint32_t v=0;
    CHECK(!pop(&r,&v));
    for(unsigned cycle=0;cycle<20;cycle++) {
        for(unsigned i=0;i<CAP;i++) CHECK(push(&r,cycle*CAP+i));
        CHECK(!push(&r,999));
        for(unsigned i=0;i<CAP;i++) { CHECK(pop(&r,&v)); CHECK(v==cycle*CAP+i); }
        CHECK(!pop(&r,&v));
    }
    CHECK(crc32((const uint8_t *)"123456789",9)==UINT32_C(0xcbf43926));
    CHECK(crc32((const uint8_t *)"",0)==0);
    const size_t lengths[]={1,63,64,65,4095,4096,4097,1048576};
    for(size_t i=0;i<sizeof lengths/sizeof lengths[0];i++) transfer_test(lengths[i],(uint32_t)i+1);
    printf("HOST_MODEL checks=%u failures=%u\n",checks,fails);
    return fails?1:0;
}
