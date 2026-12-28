/* C11 offline synthetic feature packing; not a Neuralink protocol. */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

enum { CHANNELS = 1024, PACKED_BYTES = CHANNELS / 2 };
enum status { OK = 0, BAD_ARG, BAD_SIZE, BAD_VALUE };

/* Non-overlapping input/output buffers are required. Validate before writing. */
static enum status pack(const uint8_t *src, size_t n,
                        uint8_t *dst, size_t cap) {
    if (!src || !dst) return BAD_ARG;
    if (n != CHANNELS || cap < PACKED_BYTES) return BAD_SIZE;
    for (size_t i = 0; i < n; ++i)
        if (src[i] > 15u) return BAD_VALUE;
    for (size_t i = 0; i < PACKED_BYTES; ++i)
        dst[i] = (uint8_t)(src[2u*i] | ((unsigned)src[2u*i+1u] << 4));
    return OK;
}

static enum status unpack(const uint8_t *src, size_t n,
                          uint8_t *dst, size_t cap) {
    if (!src || !dst) return BAD_ARG;
    if (n != PACKED_BYTES || cap < CHANNELS) return BAD_SIZE;
    for (size_t i = 0; i < n; ++i) {
        dst[2u*i] = (uint8_t)(src[i] & 0x0fu);
        dst[2u*i+1u] = (uint8_t)(src[i] >> 4);
    }
    return OK;
}

static unsigned passed;
static void check(int ok, const char *name) {
    if (!ok) { fprintf(stderr, "FAIL %s\n", name); exit(EXIT_FAILURE); }
    ++passed;
    printf("PASS %s\n", name);
}

int main(void) {
    uint8_t features[CHANNELS], restored[CHANNELS], packed[PACKED_BYTES];
    uint8_t saved[PACKED_BYTES];
    for (size_t i = 0; i < CHANNELS; ++i) features[i] = (uint8_t)(i % 16u);
    check(pack(features, CHANNELS, packed, sizeof packed) == OK, "pack_1024");
    check(packed[0] == 0x10u && packed[7] == 0xfeu, "defined_nibble_order");
    check(unpack(packed, sizeof packed, restored, sizeof restored) == OK, "unpack_1024");
    check(memcmp(features, restored, sizeof features) == 0, "roundtrip_all_codes");
    memcpy(saved, packed, sizeof saved);
    features[CHANNELS-1u] = 16u;
    check(pack(features, CHANNELS, packed, sizeof packed) == BAD_VALUE, "invalid_16_rejected");
    check(memcmp(saved, packed, sizeof saved) == 0, "invalid_input_no_partial_write");
    features[CHANNELS-1u] = 15u;
    check(pack(features, CHANNELS, packed, sizeof packed-1u) == BAD_SIZE, "short_pack_buffer");
    check(pack(features, CHANNELS-1u, packed, sizeof packed) == BAD_SIZE, "wrong_channel_count");
    check(unpack(packed, sizeof packed-1u, restored, sizeof restored) == BAD_SIZE, "truncated_packed_input");
    check(unpack(packed, sizeof packed, restored, sizeof restored-1u) == BAD_SIZE, "short_unpack_buffer");
    check(pack(NULL, CHANNELS, packed, sizeof packed) == BAD_ARG, "null_input");
    memset(features, 15, sizeof features);
    check(pack(features, CHANNELS, packed, sizeof packed) == OK && packed[0] == 0xffu && packed[PACKED_BYTES-1u] == 0xffu, "max_boundary");
    memset(features, 0, sizeof features);
    check(pack(features, CHANNELS, packed, sizeof packed) == OK && unpack(packed, sizeof packed, restored, sizeof restored) == OK && memcmp(features, restored, sizeof features) == 0, "zero_boundary");
    printf("RESULT %u tests passed; packed bytes per bin=%u; payload at 40 bins/s=%u bit/s\n", passed, (unsigned)PACKED_BYTES, (unsigned)(PACKED_BYTES*40u*8u));
    return EXIT_SUCCESS;
}
