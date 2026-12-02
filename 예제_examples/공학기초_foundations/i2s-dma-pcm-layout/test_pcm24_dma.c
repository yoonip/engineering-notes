#include "pcm24_dma.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

#define CHECK(condition) do { \
    if (!(condition)) { \
        fprintf(stderr, "line %d: %s\n", __LINE__, #condition); \
        exit(EXIT_FAILURE); \
    } \
} while (0)

static const uint8_t upper[] = {
    0xc7, 0xf0, 0xa5, 0x12, 0xe9, 0xba, 0xdc, 0xfe,
    0x45, 0x00, 0x00, 0x80, 0x67, 0xff, 0xff, 0x7f,
    0x89, 0xff, 0xff, 0xff, 0xab, 0x00, 0x00, 0x00
};
static const uint8_t lower[] = {
    0xf0, 0xa5, 0x12, 0xc7, 0xba, 0xdc, 0xfe, 0xe9,
    0x00, 0x00, 0x80, 0x45, 0xff, 0xff, 0x7f, 0x67,
    0xff, 0xff, 0xff, 0x89, 0x00, 0x00, 0x00, 0xab
};
static const uint8_t packed[] = {
    0xf0, 0xa5, 0x12, 0xba, 0xdc, 0xfe,
    0x00, 0x00, 0x80, 0xff, 0xff, 0x7f,
    0xff, 0xff, 0xff, 0x00, 0x00, 0x00
};
static const uint8_t halfwords[] = {
    0xa5, 0x12, 0xc7, 0xf0, 0xdc, 0xfe, 0xe9, 0xba,
    0x00, 0x80, 0x45, 0x00, 0xff, 0x7f, 0x67, 0xff,
    0xff, 0xff, 0x89, 0xff, 0x00, 0x00, 0xab, 0x00
};

static void check_fixture(enum pcm_layout layout, const uint8_t *bytes, size_t len)
{
    struct stereo_frame actual[3];
    size_t count = 0;
    CHECK(pcm_decode(layout, bytes, len, actual, 3, &count) == PCM_OK);
    CHECK(count == 3);
    CHECK(actual[0].left == 1222128 && actual[0].right == -74566);
    CHECK(actual[1].left == -8388608 && actual[1].right == 8388607);
    CHECK(actual[2].left == -1 && actual[2].right == 0);
}

static void check_wrong_layouts(void)
{
    struct stereo_frame actual[4];
    size_t count = 0;
    CHECK(pcm_decode(PCM24_LOWER32_LE, upper, sizeof(upper), actual, 4, &count) == PCM_OK);
    CHECK(count == 3);
    CHECK(actual[0].left == -5902137 && actual[0].right == -2311447);
    printf("wrong upper-as-lower: first=(%" PRId32 ",%" PRId32 ")\n",
           actual[0].left, actual[0].right);

    CHECK(pcm_decode(PCM24_PACKED_LE, upper, sizeof(upper), actual, 4, &count) == PCM_OK);
    CHECK(count == 4);
    CHECK(actual[0].left == -5902137 && actual[0].right == -4527854);
    printf("wrong upper-as-packed: %zu frames from %zu bytes (expected 3)\n",
           count, sizeof(upper));

    CHECK(pcm_decode(PCM24_UPPER32_LE, halfwords, sizeof(halfwords), actual, 4, &count) == PCM_OK);
    CHECK(count == 3);
    CHECK(actual[0].left == -997614 && actual[0].right == -4527618);
    printf("wrong halfwords-as-upper: first=(%" PRId32 ",%" PRId32 ")\n",
           actual[0].left, actual[0].right);
}

static void check_unaligned_bytes(void)
{
    _Alignas(4) const uint8_t bytes[] = {
        0x55, 0xf0, 0xa5, 0x12, 0xba, 0xdc, 0xfe
    };
    struct stereo_frame actual;
    size_t count = 0;
    CHECK(pcm_decode(PCM24_PACKED_LE, bytes + 1, sizeof(bytes) - 1, &actual, 1, &count) == PCM_OK);
    CHECK(count == 1 && actual.left == 1222128 && actual.right == -74566);
}

static void check_rejections(void)
{
    struct stereo_frame actual = {37, 41};
    size_t count = 999;
    CHECK(pcm_decode(PCM24_PACKED_LE, packed, 5, &actual, 1, &count) == PCM_PARTIAL_FRAME);
    CHECK(count == 0 && actual.left == 37 && actual.right == 41);
    count = 999;
    CHECK(pcm_decode(PCM24_PACKED_LE, packed, 12, &actual, 1, &count) == PCM_OUTPUT_TOO_SMALL);
    CHECK(count == 0 && actual.left == 37 && actual.right == 41);
    CHECK(pcm_decode((enum pcm_layout)99, packed, 6, &actual, 1, &count) == PCM_BAD_ARGUMENT);
    CHECK(pcm_decode(PCM24_PACKED_LE, NULL, 6, &actual, 1, &count) == PCM_BAD_ARGUMENT);
    CHECK(pcm_decode(PCM24_PACKED_LE, packed, 6, NULL, 1, &count) == PCM_BAD_ARGUMENT);
    CHECK(pcm_decode(PCM24_PACKED_LE, packed, 6, &actual, 1, NULL) == PCM_BAD_ARGUMENT);
    CHECK(pcm_decode(PCM24_PACKED_LE, NULL, 0, NULL, 0, &count) == PCM_OK);
    CHECK(count == 0 && actual.left == 37 && actual.right == 41);
}

int main(void)
{
    check_fixture(PCM24_UPPER32_LE, upper, sizeof(upper));
    check_fixture(PCM24_LOWER32_LE, lower, sizeof(lower));
    check_fixture(PCM24_PACKED_LE, packed, sizeof(packed));
    check_fixture(PCM24_HIGH_HALFWORD_FIRST_LE, halfwords, sizeof(halfwords));
    check_wrong_layouts();
    check_unaligned_bytes();
    check_rejections();
    puts("PASS PCM layout, sign boundaries, wrong layouts, and rejected buffers");
    return EXIT_SUCCESS;
}
