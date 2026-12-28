/* Read only this process's generic instruction counter, if Linux permits it. */
#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <stdint.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <inttypes.h>
#include <time.h>
static volatile uint64_t sink;
static uint64_t ns(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 0;return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
int main(void){
    struct perf_event_attr a={0};a.type=PERF_TYPE_HARDWARE;a.size=sizeof(a);
    a.config=PERF_COUNT_HW_INSTRUCTIONS;a.disabled=1;a.exclude_kernel=1;a.exclude_hv=1;
    a.read_format=PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING;
    int fd=(int)syscall(SYS_perf_event_open,&a,0,-1,-1,0);
    if(fd<0){int e=errno;printf("PMU BLOCKED: errno=%d (%s)\n",e,strerror(e));}
    else if(ioctl(fd,PERF_EVENT_IOC_RESET,0)<0 || ioctl(fd,PERF_EVENT_IOC_ENABLE,0)<0){puts("PMU BLOCKED: enable/reset failed");close(fd);fd=-1;}
    uint64_t t0=ns(),v=0;for(unsigned i=0;i<1000000u;i++){v=v*1664525u+i+1u;sink=v;}uint64_t t1=ns();
    printf("timer workload: iterations=1000000 elapsed_ns=%" PRIu64 " signature=%016" PRIx64 "\n",t1-t0,v);
    if(fd>=0){uint64_t r[3];if(ioctl(fd,PERF_EVENT_IOC_DISABLE,0)<0 || read(fd,r,sizeof(r))!=(ssize_t)sizeof(r) || r[2]==0)puts("PMU BLOCKED: counter read/disable or running time");else printf("PMU count=%" PRIu64 " enabled_ns=%" PRIu64 " running_ns=%" PRIu64 "\n",r[0],r[1],r[2]);close(fd);}
    return t1>=t0 && t0!=0?0:1;
}
