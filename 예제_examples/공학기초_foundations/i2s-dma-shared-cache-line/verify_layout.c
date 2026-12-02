#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { LINE_BYTES = 32, PCM_BYTES = 24 };

struct shared {
    _Alignas(LINE_BYTES) uint8_t pcm[PCM_BYTES];
    uint32_t counter;
};

struct isolated {
    _Alignas(LINE_BYTES) uint8_t pcm[LINE_BYTES];
    uint32_t counter;
};

_Static_assert(offsetof(struct shared, pcm) == 0, "PCM should start at offset zero");
_Static_assert(offsetof(struct shared, counter) == PCM_BYTES, "expected shared layout");
_Static_assert(offsetof(struct isolated, counter) == LINE_BYTES, "counter shares a line");
_Static_assert(_Alignof(struct isolated) >= LINE_BYTES, "storage under-aligned");

int main(void)
{
    struct shared bad = {0};
    struct isolated good[2] = {0};
    if ((uintptr_t)bad.pcm % LINE_BYTES != 0
        || (uintptr_t)good[0].pcm % LINE_BYTES != 0
        || (uintptr_t)good[1].pcm % LINE_BYTES != 0) {
        fputs("buffer address not aligned\n", stderr);
        return EXIT_FAILURE;
    }

    printf("shared: PCM=%zu valid=%d reserved=%zu counter=%zu\n",
           offsetof(struct shared, pcm), PCM_BYTES, sizeof(bad.pcm),
           offsetof(struct shared, counter));
    printf("isolated: PCM=%zu valid=%d reserved=%zu counter=%zu stride=%zu\n",
           offsetof(struct isolated, pcm), PCM_BYTES, sizeof(good[0].pcm),
           offsetof(struct isolated, counter), sizeof(good[0]));
    return EXIT_SUCCESS;
}
