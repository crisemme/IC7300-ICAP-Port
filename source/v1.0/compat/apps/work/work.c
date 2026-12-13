/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * WORK: RTX scheduling test app (ours), public ICAP API only. CPU-bound: it never sleeps, never
 * yields and never checks icap_should_stop(), so the runtime must terminate it (forced kill after
 * STOP is ignored). A low-priority task that hogs the CPU must not freeze the radio UI.
 * work_count is the progress counter the emulator test reads through the ELF symbol. */
#include "icap.h"

volatile unsigned work_count;

static char *num(char *p, unsigned v)
{
    char t[10];
    int n = 0;
    do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n) *p++ = t[--n];
    *p = 0;
    return p;
}

int app_main(const struct icap_svc *svc)
{
    icap_use(svc);
    icap_clear();
    unsigned k = 0;
    for (;;) {
        if (++k == (1u << 16)) {
            char b[32], *p = b;
            const char *s = "work ";
            k = 0;
            ++work_count;
            while (*s) *p++ = *s++;
            num(p, work_count);
            icap_set_line(0, b);
        }
    }
    return 0;
}
