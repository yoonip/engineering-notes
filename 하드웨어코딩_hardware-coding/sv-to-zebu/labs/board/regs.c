// C11 host-side register model. No physical mapping or board access here.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#include <stddef.h>

enum { CONTROL = 0, SCRATCH = 4, IDENT = 8 };
typedef struct { uint32_t rw[2]; } bank_t;
static int read_reg(const bank_t *b, uint32_t offset, uint32_t *out) {
    if (offset == IDENT) *out = UINT32_C(0x53495001);
    else if (offset == CONTROL || offset == SCRATCH) *out = b->rw[offset / 4];
    else return -1;
    return 0;
}
static int write_reg(bank_t *b, uint32_t offset, uint32_t value, unsigned strb) {
    if ((offset != CONTROL && offset != SCRATCH) || strb > 15) return -1;
    uint32_t mask = 0;
    for (unsigned lane = 0; lane < 4; ++lane)
        if (strb & (1u << lane)) mask |= UINT32_C(255) << (8 * lane);
    uint32_t *q = &b->rw[offset / 4];
    *q = (*q & ~mask) | (value & mask);
    return 0;
}
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "FAIL at line %d\n", __LINE__); return EXIT_FAILURE; } ++tests; } while (0)
int main(void) {
    unsigned tests = 0;
    bank_t b = {{0, 0}};
    uint32_t value = 0;
    CHECK(read_reg(&b, IDENT, &value) == 0 && value == UINT32_C(0x53495001));
    CHECK(write_reg(&b, SCRATCH, UINT32_C(0x11223344), 15) == 0);
    CHECK(write_reg(&b, SCRATCH, UINT32_C(0xaabbccdd), 5) == 0);
    CHECK(read_reg(&b, SCRATCH, &value) == 0 && value == UINT32_C(0x11bb33dd));
    CHECK(write_reg(&b, SCRATCH, 0, 0) == 0);
    CHECK(write_reg(&b, 5, 123, 15) < 0);
    CHECK(write_reg(&b, IDENT, 123, 15) < 0);
    CHECK(read_reg(&b, 12, &value) < 0);
    CHECK(read_reg(&b, CONTROL, &value) == 0 && value == 0);
    CHECK(read_reg(&b, SCRATCH, &value) == 0 && value == UINT32_C(0x11bb33dd));
    printf("PASS MMIO-MODEL checks=%u scratch=%08" PRIX32 "\n", tests, value);
    return EXIT_SUCCESS;
}
