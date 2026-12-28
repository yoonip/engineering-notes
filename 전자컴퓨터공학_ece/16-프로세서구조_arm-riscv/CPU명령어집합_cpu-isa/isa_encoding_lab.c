/* Educational RISC-V encoding and 8-bit ALU oracle; not a CPU emulator. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

static int32_t sext(uint32_t v, unsigned bits) {
    uint32_t sign = UINT32_C(1) << (bits - 1);
    return (int32_t)(v & (sign - 1)) - (int32_t)(v & sign);
}
static uint32_t enc_i(int32_t imm) {
    return (((uint32_t)imm & 0xfffu) << 20) | 0x13u;
}
static int32_t dec_i(uint32_t w) { return sext(w >> 20, 12); }
static uint32_t enc_s(int32_t imm) {
    uint32_t u = (uint32_t)imm & 0xfffu;
    return ((u >> 5) << 25) | ((u & 31u) << 7) | 0x23u;
}
static int32_t dec_s(uint32_t w) {
    return sext(((w >> 25) << 5) | ((w >> 7) & 31u), 12);
}
static uint32_t enc_b(int32_t offset) {
    uint32_t u = (uint32_t)offset & 0x1fffu;
    return ((u & 0x1000u) << 19) | ((u & 0x7e0u) << 20) |
           ((u & 0x1eu) << 7) | ((u & 0x800u) >> 4) | 0x63u;
}
static int32_t dec_b(uint32_t w) {
    return sext(((w >> 31) << 12) | (((w >> 7) & 1u) << 11) |
                (((w >> 25) & 63u) << 5) | (((w >> 8) & 15u) << 1), 13);
}
static uint32_t enc_j(int32_t offset) {
    uint32_t u = (uint32_t)offset & 0x1fffffu;
    return ((u & 0x100000u) << 11) | ((u & 0x7feu) << 20) |
           ((u & 0x800u) << 9) | (u & 0xff000u) | 0x6fu;
}
static int32_t dec_j(uint32_t w) {
    return sext(((w >> 31) << 20) | (w & 0xff000u) |
                (((w >> 20) & 1u) << 11) | (((w >> 21) & 1023u) << 1), 21);
}
static unsigned alu8_flags(uint8_t a, uint8_t b) {
    unsigned wide = (unsigned)a + (unsigned)b;
    uint8_t r = (uint8_t)wide;
    unsigned n = (r >> 7) & 1u, z = r == 0, c = wide > 255u;
    unsigned v = ((~((unsigned)a ^ b) & ((unsigned)a ^ r)) >> 7) & 1u;
    return (n << 3) | (z << 2) | (c << 1) | v; /* NZCV */
}
static int signed8(unsigned v) { return v < 128u ? (int)v : (int)v - 256; }
int main(void) {
    /* Known words independently calculated from field layout. */
    assert(dec_i(0xfff50513u) == -1);      /* addi a0,a0,-1 */
    assert(dec_s(0x00b52623u) == 12);      /* sw a1,12(a0) */
    assert(dec_b(0x00208463u) == 8);       /* beq x1,x2,+8 */
    assert(dec_j(0x008000efu) == 8);       /* jal ra,+8 */
    assert(enc_b(-4) == 0xfe000ee3u);     /* beq x0,x0,-4 */
    for (int32_t i = -2048; i <= 2047; ++i) {
        assert(dec_i(enc_i(i)) == i);
        assert(dec_s(enc_s(i)) == i);
    }
    for (int32_t i = -4096; i <= 4094; i += 2) assert(dec_b(enc_b(i)) == i);
    for (int32_t i = -1048576; i <= 1048574; i += 2) assert(dec_j(enc_j(i)) == i);
    puts("PASS immediate roundtrips: I=4096 S=4096 B=4096 J=1048576");
    for (unsigned a = 0; a < 256; ++a) {
        for (unsigned b = 0; b < 256; ++b) {
            unsigned r = (a + b) % 256u;
            int sum = signed8(a) + signed8(b);
            unsigned expect = ((r >= 128u) << 3) | ((r == 0u) << 2) |
                              ((a + b >= 256u) << 1) | (sum < -128 || sum > 127);
            assert(alu8_flags((uint8_t)a, (uint8_t)b) == expect);
        }
    }
    puts("PASS 8-bit ADD NZCV: 65536 operand pairs");
    puts("PASS known instruction words: 5");
    return 0;
}
