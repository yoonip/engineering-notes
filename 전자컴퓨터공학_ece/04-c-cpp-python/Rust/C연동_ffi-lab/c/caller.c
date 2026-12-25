#include "validation.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    RangeResult r = rust_bound_end(4, 12, 16);
    assert(r.status == VALID && r.end == 16);
    r = rust_bound_end(UINT32_MAX, 1, UINT32_MAX);
    assert(r.status == INVALID && r.end == 0);
    r = rust_bound_end(9, 0, 8);
    assert(r.status == INVALID && r.end == 0);

    const uint8_t a[] = {0, 255};
    const uint8_t b[] = {3, 254};
    BitResult bits = rust_bit_errors(a, b, sizeof a);
    assert(bits.status == VALID && bits.reserved == 0 && bits.errors == 3);
    bits = rust_bit_errors(NULL, NULL, 0);
    assert(bits.status == VALID && bits.errors == 0);
    bits = rust_bit_errors(NULL, b, 1);
    assert(bits.status == INVALID);
    bits = rust_bit_errors(NULL, NULL, SIZE_MAX);
    assert(bits.status == TOO_LONG);
    puts("C_CALLER_RUST_RANGE_AND_BUFFER_PASS");
    return 0;
}
