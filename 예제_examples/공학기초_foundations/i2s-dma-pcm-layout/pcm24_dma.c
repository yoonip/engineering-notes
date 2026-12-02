#include "pcm24_dma.h"

static int32_t signed24(uint8_t low, uint8_t middle, uint8_t high)
{
    uint32_t bits = (uint32_t)low | ((uint32_t)middle << 8) | ((uint32_t)high << 16);
    if ((bits & UINT32_C(0x800000)) != 0) {
        return (int32_t)bits - INT32_C(0x1000000);
    }
    return (int32_t)bits;
}

static int32_t decode_sample(enum pcm_layout layout, const uint8_t *p)
{
    switch (layout) {
    case PCM24_UPPER32_LE:
        return signed24(p[1], p[2], p[3]);
    case PCM24_HIGH_HALFWORD_FIRST_LE:
        return signed24(p[3], p[0], p[1]);
    case PCM24_LOWER32_LE:
    case PCM24_PACKED_LE:
        return signed24(p[0], p[1], p[2]);
    }
    return 0; /* The public function rejects invalid layouts. */
}

size_t pcm_frame_bytes(enum pcm_layout layout)
{
    switch (layout) {
    case PCM24_PACKED_LE:
        return 6;
    case PCM24_UPPER32_LE:
    case PCM24_LOWER32_LE:
    case PCM24_HIGH_HALFWORD_FIRST_LE:
        return 8;
    }
    return 0;
}

enum pcm_status pcm_decode(
    enum pcm_layout layout, const uint8_t *input, size_t input_bytes,
    struct stereo_frame *output, size_t output_capacity, size_t *frame_count
)
{
    if (frame_count == NULL) {
        return PCM_BAD_ARGUMENT;
    }
    *frame_count = 0;
    size_t stride = pcm_frame_bytes(layout);
    if (stride == 0) {
        return PCM_BAD_ARGUMENT;
    }
    if (input_bytes == 0) {
        return PCM_OK;
    }
    if (input == NULL || output == NULL) {
        return PCM_BAD_ARGUMENT;
    }

    if (input_bytes % stride != 0) {
        return PCM_PARTIAL_FRAME;
    }
    size_t frames = input_bytes / stride;
    if (frames > output_capacity) {
        return PCM_OUTPUT_TOO_SMALL;
    }

    for (size_t i = 0; i < frames; ++i, input += stride) {
        output[i].left = decode_sample(layout, input);
        output[i].right = decode_sample(layout, input + stride / 2);
    }
    *frame_count = frames;
    return PCM_OK;
}
