/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * TICK: minimal ICAP test app, independent of the RTC. Uses only the public ICAP API:
 * every 200 ms it writes an incrementing counter to line 0 with icap_set_line(), and the
 * uptime from icap_ticks() to line 1, until STOP. Used to test the native window refresh. */
#include "icap.h"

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
    unsigned count = 0;
    while (!icap_should_stop()) {
        char b[32], *p = b;
        const char *s = "tick ";
        while (*s) *p++ = *s++;
        num(p, count++);
        icap_set_line(0, b);
        p = b; s = "ms ";
        while (*s) *p++ = *s++;
        num(p, icap_ticks());
        icap_set_line(1, b);
        icap_sleep_ms(200);
    }
    return 0;
}
