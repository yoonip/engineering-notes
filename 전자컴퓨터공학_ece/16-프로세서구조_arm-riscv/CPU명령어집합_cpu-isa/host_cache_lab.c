/* Dependent pointer chasing over an owned array; no cache flushing or probing others. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <inttypes.h>
#define TRIALS 5
#define STEPS 1000000u
static volatile uint32_t sink;
static uint32_t rng=0x21a5b77du;
static uint32_t next_rand(void) { rng=rng*1664525u+1013904223u; return rng; }
static uint64_t ns(void) {
    struct timespec t; if(clock_gettime(CLOCK_MONOTONIC,&t)) exit(2);
    return (uint64_t)t.tv_sec*1000000000ull+(uint64_t)t.tv_nsec;
}
static int cmp(const void *a,const void *b) {
    double x=*(const double*)a,y=*(const double*)b; return (x>y)-(x<y);
}
static void run(size_t bytes) {
    size_t n=bytes/sizeof(uint32_t);
    uint32_t *link=malloc(bytes), *order=malloc(bytes);
    if(!link || !order) exit(3);
    for(size_t i=0;i<n;i++) order[i]=(uint32_t)i;
    for(size_t i=n-1;i>0;i--) {
        size_t j=next_rand()%(i+1); uint32_t tmp=order[i]; order[i]=order[j]; order[j]=tmp;
    }
    for(size_t i=0;i<n;i++) link[order[i]]=order[(i+1)%n];
    uint32_t p=0; for(size_t i=0;i<n;i++) p=link[p]; if(p!=0) exit(4);
    double times[TRIALS];
    for(unsigned t=0;t<TRIALS;t++) {
        uint64_t a=ns();
        for(unsigned i=0;i<STEPS;i++) p=link[p];
        uint64_t b=ns(); sink=p; times[t]=(double)(b-a)/STEPS;
    }
    qsort(times,TRIALS,sizeof(times[0]),cmp);
    printf("%zu,%u,%u,%.3f,%.3f,%.3f\n",bytes,STEPS,TRIALS,times[0],times[TRIALS/2],times[TRIALS-1]);
    free(order);free(link);
}
int main(void) {
    puts("working_set_bytes,steps_per_trial,trials,min_ns,median_ns,max_ns");
    for(size_t bytes=4096;bytes<=16777216;bytes*=4) run(bytes);
    return 0;
}
