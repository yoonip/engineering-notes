/* Host-side educational models. No real MMIO or physical hardware access. */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sched.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #x); exit(EXIT_FAILURE); } } while (0)

/* W1C: write 1 to clear only the selected status bits. */
static uint32_t w1c(uint32_t status, uint32_t write, uint32_t allowed) {
    return status & ~(write & allowed);
}
static void mmio(void) {
    CHECK(w1c(0x83u, 1u, 3u) == 0x82u);
    CHECK(w1c(0x83u, 0x80u, 3u) == 0x83u);
    CHECK(w1c(3u, 0u, 3u) == 3u);
}
/* Explicit little-endian reads avoid alignment and aliasing assumptions. */
static uint32_t le32(const uint8_t p[4]) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
static void pci_config(void) {
    const uint8_t cfg[4] = {0xee, 0x10, 0x22, 0x70};
    uint32_t id = le32(cfg);
    CHECK((id & 0xffffu) == 0x10eeu && (id >> 16) == 0x7022u);
    const uint8_t absent[4] = {255,255,255,255};
    CHECK((le32(absent) & 0xffffu) == 0xffffu);
    uint32_t bar = 0x12345004u;
    CHECK((bar & 6u) == 4u && (bar & ~15u) == 0x12345000u); /* 64-bit memory BAR low half */
}
/* Range translation model: reject unmapped and overflowed ranges. */
static bool translate(uint64_t addr, uint64_t len, uint64_t base, uint64_t size, uint64_t target, uint64_t *out) {
    if (!len || addr < base || len > size) return false;
    uint64_t off = addr - base;
    if (off > size - len || target > UINT64_MAX - off) return false;
    uint64_t start = target + off;
    if (len - 1 > UINT64_MAX - start) return false;
    *out = start; return true;
}
static void address_translation(void) {
    uint64_t out = 0;
    CHECK(translate(0x1010, 16, 0x1000, 0x100, 0x8000, &out) && out == 0x8010);
    CHECK(!translate(0x10ff, 2, 0x1000, 0x100, 0x8000, &out));
    CHECK(!translate(0x1001, 2, 0x1000, 0x100, UINT64_MAX-1, &out));
}
/* Noncoherent write-back cache model, not an ARM cache instruction test. */
static void dma_cache(void) {
    uint32_t ram = 0, cache = 0;
    cache = 42;                         /* CPU dirty cache line */
    CHECK(ram != cache);                /* device sees stale RAM */
    ram = cache;                        /* model clean before device read */
    CHECK(ram == 42);
    ram = 99;                           /* device writes RAM */
    CHECK(cache == 42);
    cache = ram;                        /* model invalidate + CPU reload */
    CHECK(cache == 99);
}
/* Aligned AXI4 INCR bursts only: power-of-two beat size, max 256 beats. */
static bool axi_burst(uint64_t addr, unsigned bytes, unsigned beats) {
    if (!bytes || bytes > 128 || (bytes & (bytes-1)) || !beats || beats > 256 || addr % bytes) return false;
    return (uint64_t)(addr & 4095u) + (uint64_t)bytes * beats <= 4096u;
}
static void axi(void) {
    CHECK(axi_burst(0xff0, 4, 4));
    CHECK(!axi_burst(0xff0, 4, 5));
    CHECK(!axi_burst(0, 3, 1) && !axi_burst(0, 4, 257));
}
/* Abstract IRQ controller: masked pending bits must not be dispatched. */
static void interrupt_model(void) {
    uint32_t pending = 7u, enabled = 2u;
    CHECK((pending & enabled) == 2u);
    pending = w1c(pending, 2u, 7u);
    CHECK((pending & enabled) == 0u && pending == 5u);
    enabled |= 4u;
    CHECK((pending & enabled) == 4u);
}
/* Actual host threads: SPSC queue publishes data with release/acquire. */
#define CAP 8u
#define COUNT 100000u
struct queue { atomic_uint head, tail; unsigned slot[CAP]; };
static struct queue q;
static void *producer(void *unused) {
    (void)unused;
    for (unsigned i=0; i<COUNT; ++i) {
        unsigned h = atomic_load_explicit(&q.head, memory_order_relaxed);
        while (h - atomic_load_explicit(&q.tail, memory_order_acquire) == CAP) sched_yield();
        q.slot[h % CAP] = i;
        atomic_store_explicit(&q.head, h+1, memory_order_release);
    }
    return NULL;
}
static void *consumer(void *unused) {
    (void)unused;
    for (unsigned i=0; i<COUNT; ++i) {
        unsigned t = atomic_load_explicit(&q.tail, memory_order_relaxed);
        while (t == atomic_load_explicit(&q.head, memory_order_acquire)) sched_yield();
        CHECK(q.slot[t % CAP] == i);
        atomic_store_explicit(&q.tail, t+1, memory_order_release);
    }
    return NULL;
}
static void ordering(void) {
    pthread_t p,c;
    atomic_init(&q.head, 0); atomic_init(&q.tail, 0);
    CHECK(pthread_create(&p, NULL, producer, NULL) == 0);
    CHECK(pthread_create(&c, NULL, consumer, NULL) == 0);
    CHECK(pthread_join(p,NULL) == 0 && pthread_join(c,NULL) == 0);
    CHECK(atomic_load(&q.head) == COUNT && atomic_load(&q.tail) == COUNT);
}
/* Software buffer pattern test; not a physical DDR qualification. */
static size_t mismatches(const uint32_t *a, size_t n, uint32_t seed) {
    size_t bad = 0;
    for (size_t i=0; i<n; ++i) bad += a[i] != (seed ^ (uint32_t)i);
    return bad;
}
static void memory_patterns(void) {
    uint32_t a[256];
    for (size_t i=0; i<256; ++i) a[i] = 0xa5a5a5a5u ^ (uint32_t)i;
    CHECK(mismatches(a,256,0xa5a5a5a5u) == 0);
    a[127] ^= 1u;
    CHECK(mismatches(a,256,0xa5a5a5a5u) == 1);
    a[127] ^= 1u;
    CHECK(mismatches(a,256,0xa5a5a5a5u) == 0);
}
/* CRC-32/ISO-HDLC, reflected polynomial; integrity, not authentication. */
static uint32_t crc32(const uint8_t *p, size_t n) {
    uint32_t c = UINT32_MAX;
    for (size_t i=0; i<n; ++i) {
        c ^= p[i];
        for (unsigned b=0;b<8;++b) c = (c>>1) ^ ((c&1u) ? 0xedb88320u : 0u);
    }
    return ~c;
}
static void integrity(void) {
    uint8_t data[] = "123456789";
    CHECK(crc32(data,9) == 0xcbf43926u);
    CHECK(crc32(data,0) == 0u);
    data[3] ^= 1u;
    CHECK(crc32(data,9) != 0xcbf43926u);
}
/* Unsigned elapsed time works across one wrap if elapsed < 2^32 ticks. */
static bool expired(uint32_t now, uint32_t start, uint32_t timeout) {
    return (uint32_t)(now-start) >= timeout;
}
static void timeout_wrap(void) {
    CHECK(!expired(102,100,3));
    CHECK(expired(103,100,3));
    CHECK(expired(1,UINT32_MAX-1,3));
}
/* Small integer golden reference for an accelerator result. */
static void accelerator(void) {
    const int8_t a[2][3] = {{1,2,3},{-1,0,2}}, b[3][2] = {{2,1},{0,-1},{3,4}};
    const int32_t expected[2][2] = {{11,11},{4,7}};
    int32_t got[2][2] = {{0}};
    for (unsigned i=0;i<2;++i) for (unsigned j=0;j<2;++j)
        for (unsigned k=0;k<3;++k) got[i][j] += (int32_t)a[i][k]*b[k][j];
    CHECK(memcmp(got,expected,sizeof got) == 0);
    got[1][1] ^= 1;
    CHECK(memcmp(got,expected,sizeof got) != 0);
}
/* ELF ident: minimal format recognition, not a full ELF loader. */
static unsigned elf_class(const uint8_t *p, size_t n) {
    if (n<16 || memcmp(p,"\x7f" "ELF",4) || (p[4]!=1 && p[4]!=2) || (p[5]!=1 && p[5]!=2) || p[6]!=1) return 0;
    return p[4];
}
static void elf(void) {
    uint8_t p[16] = {0x7f,'E','L','F',2,1,1};
    CHECK(elf_class(p,sizeof p) == 2);
    CHECK(elf_class(p,4) == 0);
    p[5]=0; CHECK(elf_class(p,sizeof p) == 0);
}
#define RUN(f) do { f(); puts("PASS " #f); } while (0)
int main(void) {
    RUN(mmio); RUN(pci_config); RUN(address_translation); RUN(dma_cache);
    RUN(axi); RUN(interrupt_model); RUN(ordering); RUN(memory_patterns);
    RUN(integrity); RUN(timeout_wrap); RUN(accelerator); RUN(elf);
    return EXIT_SUCCESS;
}
