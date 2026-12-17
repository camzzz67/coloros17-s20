/* ColorOS 17 netbpfload compat wrapper for ArtisanKRNL 4.19 (S20).
 * Runs in the bpfloader SELinux domain via the bpfloader_exec label.
 * Sets LD_PRELOAD to the uname() shim and execs netbpfload without a
 * second domain transition, so AT_SECURE stays clear and bionic honors it. */
typedef unsigned long u64;
static const char netbpfload_path[] = "/apex/com.android.tethering/bin/netbpfload";
static const char preload_entry[] = "LD_PRELOAD=/system/lib64/libuname510.so";
static char *new_envp[4096];

static inline long raw_syscall3(long n, long a, long b, long c) {
    register long x8 __asm__("x8") = n;
    register long x0 __asm__("x0") = a;
    register long x1 __asm__("x1") = b;
    register long x2 __asm__("x2") = c;
    __asm__ volatile("svc #0" : "+r"(x0) : "r"(x8), "r"(x1), "r"(x2) : "memory");
    return x0;
}

__attribute__((noreturn)) void netbpfload_wrap_main(long argc, char **argv, char **envp) {
    long n = 0;
    if (envp) {
        while (envp[n] && n < 4093) {
            const char *e = envp[n];
            /* drop any pre-existing LD_PRELOAD= entry */
            if (!(e[0]=='L' && e[1]=='D' && e[2]=='_' && e[3]=='P' && e[4]=='R' &&
                  e[5]=='E' && e[6]=='L' && e[7]=='O' && e[8]=='A' && e[9]=='D' && e[10]=='=')) {
                new_envp[n] = envp[n];
                n++;
            }
        }
    }
    new_envp[n++] = (char *)preload_entry;
    new_envp[n] = 0;
    raw_syscall3(221, (long)netbpfload_path, (long)argv, (long)new_envp);
    raw_syscall3(94, 127, 0, 0);
    __builtin_unreachable();
}
