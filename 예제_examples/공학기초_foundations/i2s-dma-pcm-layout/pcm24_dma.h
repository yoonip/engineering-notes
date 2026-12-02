#ifndef PCM24_DMA_H
#define PCM24_DMA_H

#include <stddef.h>
#include <stdint.h>

enum pcm_layout {
    PCM24_UPPER32_LE,
    PCM24_LOWER32_LE,
    PCM24_PACKED_LE,
    PCM24_HIGH_HALFWORD_FIRST_LE
};

enum pcm_status {
    PCM_OK,
    PCM_BAD_ARGUMENT,
    PCM_PARTIAL_FRAME,
    PCM_OUTPUT_TOO_SMALL
};

struct stereo_frame {
    int32_t left;
    int32_t right;
};

/* Returns zero for an unknown layout. */
size_t pcm_frame_bytes(enum pcm_layout layout);

/* Source and destination must not overlap. Each input frame contains L then R.
 * On failure the output is untouched and *frame_count is zero if supplied. */
enum pcm_status pcm_decode(
    enum pcm_layout layout, const uint8_t *input, size_t input_bytes,
    struct stereo_frame *output, size_t output_capacity, size_t *frame_count
);

#endif
