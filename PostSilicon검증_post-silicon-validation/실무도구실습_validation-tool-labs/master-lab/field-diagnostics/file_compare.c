/* POSIX offline binary comparator: regular files only, no device writes. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>

#define CHUNK 65536u
static int open_regular(const char *path) {
    int fd = open(path, O_RDONLY | O_NONBLOCK | O_NOFOLLOW);
    struct stat s;
    if (fd < 0) return -1;
    if (fstat(fd, &s) < 0 || !S_ISREG(s.st_mode)) {
        close(fd); errno = EINVAL; return -1;
    }
    return fd;
}
/* read() can return fewer bytes than requested; fill until capacity or EOF. */
static ssize_t fill(int fd, unsigned char *p, size_t capacity) {
    size_t n = 0;
    while (n < capacity) {
        ssize_t r = read(fd, p + n, capacity - n);
        if (r == 0) break;
        if (r < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        n += (size_t)r;
    }
    return (ssize_t)n;
}
int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: %s expected.bin observed.bin\n", argv[0]); return 2; }
    int a = open_regular(argv[1]);
    if (a < 0) { perror("expected"); return 2; }
    int b = open_regular(argv[2]);
    if (b < 0) { perror("observed"); close(a); return 2; }
    unsigned char x[CHUNK], y[CHUNK];
    uintmax_t offset = 0, mismatches = 0, first = UINTMAX_MAX, total_a = 0, total_b = 0;
    int rc = 0;
    for (;;) {
        ssize_t na = fill(a, x, sizeof x), nb = fill(b, y, sizeof y);
        if (na < 0 || nb < 0) { perror("read"); rc = 2; break; }
        if (na == 0 && nb == 0) break;
        size_t common = (size_t)(na < nb ? na : nb);
        size_t span = (size_t)(na > nb ? na : nb);
        if (offset > UINTMAX_MAX - span) { fprintf(stderr, "offset overflow\n"); rc = 2; break; }
        for (size_t i = 0; i < common; ++i) {
            if (x[i] != y[i]) {
                if (first == UINTMAX_MAX) first = offset + i;
                ++mismatches;
            }
        }
        if (span > common) {
            if (first == UINTMAX_MAX) first = offset + common;
            mismatches += span - common;
        }
        offset += span;
        total_a += (uintmax_t)na;
        total_b += (uintmax_t)nb;
    }
    if (close(a) < 0) rc = 2;
    if (close(b) < 0) rc = 2;
    if (rc == 2) return rc;
    if (mismatches) {
        printf("DIFFER expected_bytes=%" PRIuMAX " observed_bytes=%" PRIuMAX
               " mismatches=%" PRIuMAX " first=%" PRIuMAX "\n", total_a, total_b, mismatches, first);
        return 1;
    }
    printf("MATCH bytes=%" PRIuMAX " mismatches=0\n", total_a);
    return 0;
}
