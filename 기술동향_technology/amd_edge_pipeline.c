/* Synthetic local video pipeline; not an AMD ISP or OpenAMP implementation. */
#include <stdint.h>
#include <stdio.h>
#include <stddef.h>

enum { PIXELS = 256, FRAMES = 100 };

static uint8_t gray(uint8_t r, uint8_t g, uint8_t b) {
    return (uint8_t)((77u*r + 150u*g + 29u*b + 128u) >> 8);
}

static uint8_t reference(uint8_t r, uint8_t g, uint8_t b) {
    return (uint8_t)(77.0/256.0*r + 150.0/256.0*g + 29.0/256.0*b + 0.5);
}

static uint32_t checksum(const uint8_t *p, size_t n) {
    uint32_t h = UINT32_C(2166136261);
    for (size_t i = 0; i < n; ++i) {
        h ^= p[i];
        h *= UINT32_C(16777619);
    }
    return h;
}

static int verify(unsigned expected, unsigned received, const uint8_t *p,
                  size_t n, uint32_t expected_hash) {
    return expected == received && checksum(p,n) == expected_hash;
}

int main(void) {
    uint8_t pixels[PIXELS], gold[PIXELS];
    unsigned comparisons = 0, rejection_checks = 0;
    if (gray(0,0,0) != 0 || gray(255,255,255) != 255 ||
        gray(255,0,0) != 77 || gray(0,255,0) != 149 || gray(0,0,255) != 29)
        return 1;
    for (unsigned f = 0; f < FRAMES; ++f) {
        for (unsigned i = 0; i < PIXELS; ++i) {
            uint8_t r = (uint8_t)(i+f), g = (uint8_t)(3*i+7*f), b = (uint8_t)(5*i+11*f);
            pixels[i] = gray(r,g,b);
            gold[i] = reference(r,g,b);
            if (pixels[i] != gold[i]) return 2;
            ++comparisons;
        }
        const uint32_t expected_hash = checksum(gold,PIXELS);
        if (!verify(f,f,pixels,PIXELS,expected_hash)) return 3;
        if (verify(f,f+1,pixels,PIXELS,expected_hash)) return 4;
        ++rejection_checks;
        pixels[0] ^= UINT8_C(1);
        if (verify(f,f,pixels,PIXELS,expected_hash)) return 5;
        ++rejection_checks;
    }
    printf("PASS frames=%u pixel_comparisons=%u rejection_checks=%u\n",
           (unsigned)FRAMES, comparisons, rejection_checks);
    return 0;
}
