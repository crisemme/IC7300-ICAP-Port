/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * XDEC: native DECODE text test app (ours), public ICAP API only. Every 500 ms it sends one
 * numbered line with icap_decode_out() until STOP; line 1 shows icap_mode(). xdec_sent is read by the emulator test. */
#include "icap.h"

volatile unsigned xdec_sent;

int app_main(const struct icap_svc *svc)
{
    icap_use(svc);
    icap_clear();
    icap_set_line(0, "XDEC: DECODE text test");
    char mode[8], line[24] = "mode: ";
    int n = icap_mode(mode, sizeof mode);
    for (int i = 0; i < (n > 0 ? n : 0); ++i)
        line[6 + i] = mode[i];
    line[6 + (n > 0 ? n : 0)] = 0;
    if (n <= 0) { line[6] = '-'; line[7] = 0; }
    icap_set_line(1, line);
    while (!icap_should_stop()) {
        char b[24] = "XDEC LINE ";
        unsigned v = xdec_sent, n = 0;
        char t[10];
        do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v);
        char *p = b + 10;
        while (n) *p++ = t[--n];
        *p = 0;
        if (icap_decode_out(b) == 0)
            ++xdec_sent;
        icap_sleep_ms(500);
    }
    return 0;
}
