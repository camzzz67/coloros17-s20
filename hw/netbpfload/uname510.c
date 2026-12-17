typedef unsigned long usize;
struct utsname_fake {
    char sysname[65];
    char nodename[65];
    char release[65];
    char version[65];
    char machine[65];
    char domainname[65];
};
#if defined(__aarch64__)
#define NR_UNX 160
#else
#define NR_UNX 63
#endif
int uname(struct utsname_fake *buf) {
    register long x0 asm("x0") = (long)buf;
    register long x8 asm("x8") = NR_UNX;
    asm volatile("svc #0" : "+r"(x0) : "r"(x8) : "memory", "cc");
    if (x0 == 0) {
        static const char fake[16] = {'5','.','1','0','.','1','9','9',0,0,0,0,0,0,0,0};
        for (int i = 0; i < 16; i++) buf->release[i] = fake[i];
        return 0;
    }
    return (int)x0;
}
