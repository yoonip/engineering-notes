/* Native C11/POSIX thread exercise; no privileged or device access. */
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sched.h>

#define WORKERS 4u
#define ITER 100000u
#define MESSAGES 20000u
static _Atomic unsigned counter;
static _Atomic unsigned ready;
static uint32_t payload;
static unsigned mismatches;
static void require(int ok) { if (!ok) abort(); }
static void *increment(void *unused) {
    (void)unused;
    for (unsigned i = 0; i < ITER; ++i)
        atomic_fetch_add_explicit(&counter, 1u, memory_order_relaxed);
    return NULL;
}
static void *producer(void *unused) {
    (void)unused;
    for (uint32_t i = 1; i <= MESSAGES; ++i) {
        while (atomic_load_explicit(&ready, memory_order_acquire) != 0u)
            sched_yield();
        payload = i ^ UINT32_C(0xa5a55a5a);
        atomic_store_explicit(&ready, 1u, memory_order_release);
    }
    return NULL;
}
static void *consumer(void *unused) {
    (void)unused;
    for (uint32_t i = 1; i <= MESSAGES; ++i) {
        while (atomic_load_explicit(&ready, memory_order_acquire) != 1u)
            sched_yield();
        if (payload != (i ^ UINT32_C(0xa5a55a5a))) ++mismatches;
        atomic_store_explicit(&ready, 0u, memory_order_release);
    }
    return NULL;
}
int main(void) {
    pthread_t threads[WORKERS], p, c;
    for (unsigned i = 0; i < WORKERS; ++i)
        require(pthread_create(&threads[i], NULL, increment, NULL) == 0);
    for (unsigned i = 0; i < WORKERS; ++i)
        require(pthread_join(threads[i], NULL) == 0);
    unsigned n = atomic_load_explicit(&counter, memory_order_relaxed);
    printf("atomic increments: expected=%u actual=%u\n", WORKERS * ITER, n);
    require(n == WORKERS * ITER);
    require(pthread_create(&p, NULL, producer, NULL) == 0);
    require(pthread_create(&c, NULL, consumer, NULL) == 0);
    require(pthread_join(p, NULL) == 0);
    require(pthread_join(c, NULL) == 0);
    printf("message transfers: %u mismatches=%u\n", MESSAGES, mismatches);
    require(mismatches == 0u);
    puts("PASS native host only");
    return 0;
}
