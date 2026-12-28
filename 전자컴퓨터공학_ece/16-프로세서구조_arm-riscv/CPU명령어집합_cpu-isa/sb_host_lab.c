#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#define N 1000u
static _Atomic unsigned x,y;
static unsigned r[2];
static pthread_barrier_t start,end;
struct cfg { unsigned id, mode; };
static void check(int ok) { if (!ok) abort(); }
static void wait_at(pthread_barrier_t *b) {
    int rc=pthread_barrier_wait(b); check(rc==0 || rc==PTHREAD_BARRIER_SERIAL_THREAD);
}
static void *worker(void *arg) {
    struct cfg p=*(struct cfg*)arg;
    _Atomic unsigned *own=p.id?&y:&x, *other=p.id?&x:&y;
    for (unsigned i=0;i<N;i++) {
        wait_at(&start);
        if (p.mode==2) {
            atomic_store_explicit(own,1,memory_order_seq_cst);
            r[p.id]=atomic_load_explicit(other,memory_order_seq_cst);
        } else {
            atomic_store_explicit(own,1,memory_order_relaxed);
            if (p.mode==1) atomic_thread_fence(memory_order_seq_cst);
            r[p.id]=atomic_load_explicit(other,memory_order_relaxed);
        }
        wait_at(&end);
    }
    return NULL;
}
int main(void) {
    const char *name[]={"relaxed","sc_fence","seq_cst"};
    for (unsigned mode=0;mode<3;mode++) {
        pthread_t t[2]; struct cfg c[2]={{0,mode},{1,mode}};
        unsigned hist[4]={0};
        check(!pthread_barrier_init(&start,NULL,3)); check(!pthread_barrier_init(&end,NULL,3));
        check(!pthread_create(&t[0],NULL,worker,&c[0])); check(!pthread_create(&t[1],NULL,worker,&c[1]));
        for (unsigned i=0;i<N;i++) {
            atomic_store_explicit(&x,0,memory_order_relaxed);
            atomic_store_explicit(&y,0,memory_order_relaxed);
            wait_at(&start); wait_at(&end);
            check(r[0]<=1 && r[1]<=1); hist[2*r[0]+r[1]]++;
        }
        check(!pthread_join(t[0],NULL)); check(!pthread_join(t[1],NULL));
        check(!pthread_barrier_destroy(&start)); check(!pthread_barrier_destroy(&end));
        printf("%s: 00=%u 01=%u 10=%u 11=%u total=%u\n",name[mode],hist[0],hist[1],hist[2],hist[3],N);
        if (mode) check(hist[0]==0);
    }
    puts("PASS: outcome totals and SC/fenced exclusion (host only)");
    return 0;
}
