/* Portable C11 one-time publication example; not AMD-specific measurement. */
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <sched.h>

static uint32_t payload[256];
static atomic_int ready = ATOMIC_VAR_INIT(0);
static int mismatch;

static uint32_t golden(unsigned i) { return (uint32_t)i * 17u + 3u; }

static void *produce(void *unused) {
    (void)unused;
    for (unsigned i = 0; i < 256; ++i) payload[i] = golden(i);
    atomic_store_explicit(&ready, 1, memory_order_release);
    return NULL;
}

static void *consume(void *unused) {
    (void)unused;
    while (!atomic_load_explicit(&ready, memory_order_acquire)) sched_yield();
    for (unsigned i = 0; i < 256; ++i)
        if (payload[i] != golden(i)) ++mismatch;
    return NULL;
}

int main(void) {
    pthread_t p, c;
    if (pthread_create(&p, NULL, produce, NULL)) return 2;
    if (pthread_create(&c, NULL, consume, NULL)) {
        pthread_join(p, NULL);
        return 2;
    }
    if (pthread_join(p, NULL) || pthread_join(c, NULL)) return 2;
    printf("publication elements=256 mismatches=%d\n", mismatch);
    return mismatch ? 1 : 0;
}
