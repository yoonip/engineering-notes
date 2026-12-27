/* Host-only C11 SPSC queue. Not a hardware DMA descriptor implementation. */
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
#include <sched.h>

#define CAPACITY 64u
#define ITEMS 100000u
struct packet { uint32_t seq, tag; };
struct queue {
    struct packet slots[CAPACITY];
    atomic_uint head, tail;
};
static uint32_t tag(uint32_t seq) {
    return (seq ^ UINT32_C(0x5a5aa5a5)) * UINT32_C(2654435761);
}
static struct packet packet(uint32_t seq) {
    return (struct packet){seq, tag(seq)};
}
static bool matches(struct packet p, uint32_t seq) {
    return p.seq == seq && p.tag == tag(seq);
}
static void queue_init(struct queue *q) {
    atomic_init(&q->head, 0u);
    atomic_init(&q->tail, 0u);
}
/* Producer only. Publish a completed slot with release ordering. */
static bool queue_push(struct queue *q, struct packet p) {
    unsigned t = atomic_load_explicit(&q->tail, memory_order_relaxed);
    unsigned next = (t + 1u) % CAPACITY;
    if (next == atomic_load_explicit(&q->head, memory_order_acquire)) return false;
    q->slots[t] = p;
    atomic_store_explicit(&q->tail, next, memory_order_release);
    return true;
}
/* Consumer only. Acquire the publication before reading a slot. */
static bool queue_pop(struct queue *q, struct packet *p) {
    unsigned h = atomic_load_explicit(&q->head, memory_order_relaxed);
    if (h == atomic_load_explicit(&q->tail, memory_order_acquire)) return false;
    *p = q->slots[h];
    atomic_store_explicit(&q->head, (h + 1u) % CAPACITY, memory_order_release);
    return true;
}
#define REQUIRE(x) do { if (!(x)) { fprintf(stderr,"FAIL %s:%d %s\n",__FILE__,__LINE__,#x); return 1; } } while (0)
static int unit(void) {
    struct queue q; struct packet p;
    queue_init(&q);
    REQUIRE(!queue_pop(&q, &p));
    for (uint32_t round = 0; round < 32; ++round) {
        uint32_t base = round * (CAPACITY - 1u);
        for (uint32_t i = 0; i < CAPACITY - 1u; ++i) REQUIRE(queue_push(&q,packet(base+i)));
        REQUIRE(!queue_push(&q,packet(999999u)));
        for (uint32_t i = 0; i < CAPACITY - 1u; ++i) {
            REQUIRE(queue_pop(&q,&p)); REQUIRE(matches(p,base+i));
        }
        REQUIRE(!queue_pop(&q,&p));
    }
    puts("PASS empty/full/wrap and FIFO order"); return 0;
}
static int negative(void) {
    struct packet p=packet(42u);
    REQUIRE(matches(p,42u));
    p.tag ^= UINT32_C(1); REQUIRE(!matches(p,42u));
    p=packet(43u); REQUIRE(!matches(p,42u));
    puts("PASS corrupted tag and wrong sequence rejected"); return 0;
}
struct context { struct queue q; atomic_bool stop; unsigned consumed; };
static void *producer(void *arg) {
    struct context *c=arg;
    for (uint32_t i=0; i<ITEMS; ++i) {
        while (!queue_push(&c->q,packet(i))) {
            if (atomic_load_explicit(&c->stop,memory_order_relaxed)) return NULL;
            sched_yield();
        }
        if (atomic_load_explicit(&c->stop,memory_order_relaxed)) return NULL;
    }
    return NULL;
}
static void *consumer(void *arg) {
    struct context *c=arg;
    for (uint32_t i=0; i<ITEMS; ++i) {
        struct packet p;
        while (!queue_pop(&c->q,&p)) {
            if (atomic_load_explicit(&c->stop,memory_order_relaxed)) return NULL;
            sched_yield();
        }
        if (!matches(p,i)) {
            atomic_store_explicit(&c->stop,true,memory_order_relaxed);
            return NULL;
        }
        ++c->consumed;
    }
    return NULL;
}
static int threaded(void) {
    struct context c; pthread_t a,b;
    queue_init(&c.q); atomic_init(&c.stop,false); c.consumed=0;
    REQUIRE(pthread_create(&a,NULL,producer,&c)==0);
    if (pthread_create(&b,NULL,consumer,&c)!=0) {
        atomic_store_explicit(&c.stop,true,memory_order_relaxed);
        (void)pthread_join(a,NULL); return 1;
    }
    REQUIRE(pthread_join(b,NULL)==0);
    REQUIRE(pthread_join(a,NULL)==0);
    REQUIRE(!atomic_load_explicit(&c.stop,memory_order_relaxed));
    REQUIRE(c.consumed==ITEMS);
    struct packet p; REQUIRE(!queue_pop(&c.q,&p));
    printf("PASS threaded items=%u\n",c.consumed); return 0;
}
int main(int argc,char **argv) {
    if (argc!=2) return 2;
    if (!strcmp(argv[1],"unit")) return unit();
    if (!strcmp(argv[1],"negative")) return negative();
    if (!strcmp(argv[1],"threaded")) return threaded();
    return 2;
}
