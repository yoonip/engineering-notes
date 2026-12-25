#include "validation.h"

size_t c_header_size(void) { return sizeof(Header); }
size_t c_header_alignment(void) { return _Alignof(Header); }
size_t c_address_offset(void) { return offsetof(Header, address); }
size_t c_length_offset(void) { return offsetof(Header, length); }

uint32_t c_bitcount(uint32_t value) {
    uint32_t result = 0;
    /* Independent reference: scan every bit, rather than using the Rust
       population-count intrinsic. */
    for (unsigned i = 0; i < 32; ++i) {
        result += (value >> i) & UINT32_C(1);
    }
    return result;
}

uint32_t c_apply_twice(uint32_t (*operation)(uint32_t), uint32_t value) {
    return operation(operation(value));
}
