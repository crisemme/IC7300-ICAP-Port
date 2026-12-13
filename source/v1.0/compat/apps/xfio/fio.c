/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * XFIO: file-service concurrency test app (ours), public ICAP API only. From the RTX app task it
 * rewrites and reads back \FIOTEST.BIN (SD root) in a loop, checking every byte, while the test
 * drives UI-thread SD traffic (Homebrew Apps directory scans). Counters are read by the emulator
 * test through the ELF symbols; the window shows them too. Honours STOP. */
#include "icap.h"

#define LEN 4096u
volatile unsigned fio_rounds, fio_ok, fio_err, fio_mismatch;
volatile int fio_last_rc;
static unsigned char wbuf[LEN], rbuf[LEN];

static char *num(char *p, unsigned v)
{
    char t[10];
    int n = 0;
    do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n) *p++ = t[--n];
    *p = 0;
    return p;
}

static int fail(int rc) { ++fio_err; fio_last_rc = rc; return rc; }

static int round_trip(unsigned seed)
{
    for (unsigned i = 0; i < LEN; ++i)
        wbuf[i] = (unsigned char)(i * 31u + seed);
    int fd = icap_open("FIOTEST.BIN", ICAP_O_WRITE | ICAP_O_ROOT);
    if (fd < 0) return fail(fd);
    int n = icap_write(fd, wbuf, LEN);
    int rc = icap_close(fd);
    if (n != (int)LEN) return fail(n < 0 ? n : -100);
    if (rc) return fail(rc);
    for (int k = 0; k < 4; ++k) {
        fd = icap_open("FIOTEST.BIN", ICAP_O_READ | ICAP_O_ROOT);
        if (fd < 0) return fail(fd);
        n = icap_read(fd, rbuf, LEN);
        rc = icap_close(fd);
        if (n != (int)LEN) return fail(n < 0 ? n : -101);
        if (rc) return fail(rc);
        for (unsigned i = 0; i < LEN; ++i)
            if (rbuf[i] != wbuf[i]) { ++fio_mismatch; return -102; }
        ++fio_ok;
    }
    return 0;
}

int app_main(const struct icap_svc *svc)
{
    icap_use(svc);
    icap_clear();
    while (!icap_should_stop()) {
        round_trip(fio_rounds);
        ++fio_rounds;
        char b[40], *p = b;
        const char *s = "ok ";
        while (*s) *p++ = *s++;
        p = num(p, fio_ok);
        s = " err ";
        while (*s) *p++ = *s++;
        p = num(p, fio_err);
        s = " bad ";
        while (*s) *p++ = *s++;
        num(p, fio_mismatch);
        icap_set_line(0, b);
    }
    icap_remove("FIOTEST.BIN", ICAP_O_ROOT);
    return 0;
}
