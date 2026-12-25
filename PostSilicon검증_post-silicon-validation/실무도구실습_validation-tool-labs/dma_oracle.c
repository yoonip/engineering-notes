/* Host-only transfer oracle. No device access or real DMA. */
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int number(const char *s, size_t *out) {
    char *end;
    unsigned long long n;
    if (*s < '0' || *s > '9') return 0;
    errno = 0;
    n = strtoull(s, &end, 10);
    if (errno || *end || n > SIZE_MAX) return 0;
    *out = (size_t)n;
    return 1;
}

/* Deterministic, index-dependent byte pattern; not a cryptographic hash. */
static uint8_t pattern(size_t i) {
    uint32_t x = (uint32_t)i * UINT32_C(0x9e3779b1);
    x ^= x >> 16;
    x *= UINT32_C(0x85ebca6b);
    x ^= x >> 13;
    return (uint8_t)x;
}

int main(int argc, char **argv) {
    size_t n, inject = 0;
    if ((argc != 2 && argc != 3) || !number(argv[1], &n) ||
        n == 0 || n > 16777216 ||
        (argc == 3 && (!number(argv[2], &inject) || inject >= n))) {
        fprintf(stderr, "usage: %s bytes(1..16777216) [flip_byte_index]\n", argv[0]);
        return 2;
    }
    uint8_t *tx = malloc(n), *rx = malloc(n);
    if (!tx || !rx) { free(tx); free(rx); return 2; }
    for (size_t i = 0; i < n; ++i) tx[i] = pattern(i);
    /* memcpy is the MOCK transport. Substitute an approved driver adapter only. */
    memcpy(rx, tx, n);
    if (argc == 3) rx[inject] ^= UINT8_C(1);
    size_t mismatches = 0, first = n;
    for (size_t i = 0; i < n; ++i) {
        if (rx[i] != pattern(i)) {
            if (first == n) first = i;
            ++mismatches;
        }
    }
    if (mismatches) {
        printf("FAIL bytes=%zu mismatches=%zu first=%zu expected=%02x actual=%02x\n",
               n, mismatches, first, (unsigned)pattern(first), (unsigned)rx[first]);
    } else {
        printf("PASS bytes=%zu mismatches=0\n", n);
    }
    free(tx); free(rx);
    return mismatches ? 1 : 0;
}
