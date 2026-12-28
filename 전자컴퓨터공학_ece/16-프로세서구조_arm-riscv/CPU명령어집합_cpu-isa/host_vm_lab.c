/* Local process memory only. Child faults are intentional and isolated. */
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
static void require(int ok) { if (!ok) { perror("require"); exit(1); } }
static void fault_handler(int sig, siginfo_t *info, void *ctx) {
    (void)ctx;
    _exit(sig == SIGSEGV && info->si_code == SEGV_ACCERR ? 77 : 78);
}
static void expect_denied(volatile unsigned char *p, int write_access, const char *name) {
    pid_t pid = fork(); require(pid >= 0);
    if (!pid) {
        struct sigaction sa = {0};
        sa.sa_sigaction = fault_handler; sa.sa_flags = SA_SIGINFO;
        sigemptyset(&sa.sa_mask);
        if (sigaction(SIGSEGV, &sa, NULL)) _exit(79);
        if (write_access) *p = 0x99; else { volatile unsigned char v = *p; (void)v; }
        _exit(80);
    }
    int status; require(waitpid(pid, &status, 0) == pid);
    require(WIFEXITED(status) && WEXITSTATUS(status) == 77);
    printf("PASS %s: SIGSEGV/SEGV_ACCERR in child\n", name);
}
int main(void) {
    long z = sysconf(_SC_PAGESIZE); require(z > 0); size_t page = (size_t)z;
    volatile unsigned char *p = mmap(NULL, 2*page, PROT_READ|PROT_WRITE,
                                      MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
    require(p != MAP_FAILED);
    p[0]=0x12; p[page-1]=0x34; p[page]=0x56; p[2*page-1]=0x78;
    require(p[0]==0x12 && p[page-1]==0x34 && p[page]==0x56 && p[2*page-1]==0x78);
    printf("PASS RW boundaries: page_size=%zu\n", page);
    require(mprotect((void*)p,page,PROT_READ)==0);
    require(p[0]==0x12 && p[page-1]==0x34); puts("PASS read-only read");
    expect_denied(p,1,"read-only write");
    require(mprotect((void*)(p+page),page,PROT_NONE)==0);
    expect_denied(p+page,0,"PROT_NONE read");
    expect_denied(p+page,1,"PROT_NONE write");
    require(mprotect((void*)p,2*page,PROT_READ|PROT_WRITE)==0);
    p[0]=0xAB; p[page]=0xCD; require(p[0]==0xAB && p[page]==0xCD);
    puts("PASS restored RW"); require(munmap((void*)p,2*page)==0);
    puts("PASS unmap"); return 0;
}
