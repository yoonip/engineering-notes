#include "pcm24_dma.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int read_pcm(FILE *file, enum pcm_layout layout)
{
    enum { BATCH_FRAMES = 128 };
    uint8_t bytes[BATCH_FRAMES * 8];
    struct stereo_frame frames[BATCH_FRAMES];
    size_t chunk_bytes = BATCH_FRAMES * pcm_frame_bytes(layout);
    size_t index = 0;
    puts("frame,left,right");
    for (;;) {
        size_t received = fread(bytes, 1, chunk_bytes, file);
        if (ferror(file)) {
            fputs("unable to read the PCM dump\n", stderr);
            return EXIT_FAILURE;
        }
        size_t count;
        if (pcm_decode(layout, bytes, received, frames, BATCH_FRAMES, &count) != PCM_OK) {
            fputs("dump ends between stereo frames for the selected layout\n", stderr);
            return EXIT_FAILURE;
        }
        for (size_t i = 0; i < count; ++i, ++index) {
            printf("%zu,%" PRId32 ",%" PRId32 "\n", index, frames[i].left, frames[i].right);
        }
        if (received < chunk_bytes) {
            return EXIT_SUCCESS;
        }
    }
}

int main(int argc, char **argv)
{
    static const struct {
        const char *name;
        enum pcm_layout layout;
    } choices[] = {
        { "upper32-le", PCM24_UPPER32_LE },
        { "lower32-le", PCM24_LOWER32_LE },
        { "packed-le", PCM24_PACKED_LE },
        { "halfwords-le", PCM24_HIGH_HALFWORD_FIRST_LE }
    };

    if (argc == 3) {
        for (size_t i = 0; i < sizeof(choices) / sizeof(choices[0]); ++i) {
            if (strcmp(argv[1], choices[i].name) != 0) {
                continue;
            }
            FILE *file = fopen(argv[2], "rb");
            if (file == NULL) {
                perror("unable to open the PCM dump");
                return EXIT_FAILURE;
            }
            int result = read_pcm(file, choices[i].layout);
            fclose(file);
            return result;
        }
    }
    fputs("usage: pcm24_dump upper32-le|lower32-le|packed-le|halfwords-le dump.bin\n",
          stderr);
    return EXIT_FAILURE;
}
