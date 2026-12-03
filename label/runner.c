/* Linux x86-64 worker runtime. Apply process limits and a syscall allowlist
 * before any constructors or test code can run. No files or sockets are opened
 * by the worker, and it cannot spawn processes. */
#include "runner.h"
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <math.h>
#include <stdio.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <unistd.h>

#define ALLOW(call) \
    BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, SYS_##call, 0, 1), \
    BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW)

static void set_limit(int resource, rlim_t ceiling) {
    struct rlimit limit = {ceiling, ceiling};
    if (setrlimit(resource, &limit)) _exit(125);
}

static void restrict_process(void) {
    struct sock_filter instructions[] = {
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, arch)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, AUDIT_ARCH_X86_64, 1, 0),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS),
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),
        ALLOW(read), ALLOW(write), ALLOW(writev), ALLOW(close), ALLOW(fstat),
        ALLOW(newfstatat), ALLOW(lseek), ALLOW(ioctl),
        ALLOW(brk), ALLOW(mmap), ALLOW(mprotect), ALLOW(munmap), ALLOW(mremap),
        ALLOW(madvise), ALLOW(getrandom), ALLOW(futex), ALLOW(clock_gettime),
        ALLOW(gettimeofday), ALLOW(rt_sigaction), ALLOW(rt_sigprocmask),
        ALLOW(rt_sigreturn), ALLOW(exit), ALLOW(exit_group),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS),
    };
    struct sock_fprog program = {
        sizeof(instructions) / sizeof(instructions[0]), instructions
    };
    set_limit(RLIMIT_CORE, 0);
    set_limit(RLIMIT_FSIZE, 131072);
    set_limit(RLIMIT_AS, 128UL * 1024 * 1024);
    set_limit(RLIMIT_CPU, 5);
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) ||
        prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &program)) _exit(125);
}

__attribute__((section(".preinit_array"), used))
static void (*const on_start)(void) = restrict_process;

void __si_out(const char *text) { fputs(text, stdout); }

void __si_string(const char *value, size_t bound) {
    if (!value) { __si_out("null"); return; }
    putchar('"');
    for (size_t i = 0; i < bound && value[i]; ++i) {
        unsigned char ch = value[i];
        if (ch == '"' || ch == '\\') putchar('\\');
        if (ch < 32) printf("\\u%04x", ch);
        else putchar(ch);
    }
    putchar('"');
}

void __si_float(double value) {
    if (isnan(value)) __si_out("NaN");
    else if (isinf(value)) __si_out(value < 0 ? "-Infinity" : "Infinity");
    else printf("%.17g", value);
}
