/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * XKIO: forced-termination-during-I/O test app (ours), public ICAP API only. Writes one 32 KB file
 * at the SD root, then reads it back in a loop forever, never checking icap_should_stop(): the
 * runtime has to kill it, most likely while the task waits inside the stock file RPC. The test
 * watches kio_buf (the read destination) to see whether the RPC writes app memory after the kill. */
#include "icap.h"

#define LEN 32768u
volatile unsigned kio_rounds, kio_err;
unsigned char kio_buf[LEN] __attribute__((aligned(8)));

int app_main(const struct icap_svc *svc)
{
    icap_use(svc);
    icap_clear();
    for (unsigned i = 0; i < LEN; ++i)
        kio_buf[i] = (unsigned char)i;
    int fd = icap_open("KIOTEST.BIN", ICAP_O_WRITE | ICAP_O_ROOT);
    if (fd >= 0) {
        icap_write(fd, kio_buf, LEN);
        icap_close(fd);
    }
    icap_set_line(0, "reading, ignores STOP");
    for (;;) {
        fd = icap_open("KIOTEST.BIN", ICAP_O_READ | ICAP_O_ROOT);
        if (fd < 0) { ++kio_err; continue; }
        if (icap_read(fd, kio_buf, LEN) != (int)LEN) ++kio_err;
        icap_close(fd);
        ++kio_rounds;
    }
    return 0;
}
