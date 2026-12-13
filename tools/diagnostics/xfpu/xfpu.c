/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * XFPU: FPU context isolation test app (ours), built with "fpu": "vfpv3-d16".
 * Each round loads a seed-derived pattern into d0-d15 and sets FPSCR to round-towards-zero,
 * spins long enough to be preempted many times (tick ISR, stock tasks -- some of which use VFP,
 * e.g. the DECODE scope), then checks every register and FPSCR. A compiler-generated float
 * computation is also repeated and compared with its first result. Counters are read by the
 * emulator test through the ELF symbols and shown in the window. */
#include "icap.h"

volatile uint32_t xf_rounds, xf_reg_errors, xf_fpscr_errors, xf_calc_errors, xf_first_bad;

#define D16 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15
__attribute__((noinline)) static uint32_t round_trip(uint32_t seed, uint32_t spin)
{
    uint32_t bad;
    __asm__ volatile(
        "vmrs   r4, fpscr\n\t"
        "bic    r5, r4, #0x00c00000\n\t"
        "orr    r5, r5, #0x00c00000\n\t"          /* RMode = round towards zero */
        "vmsr   fpscr, r5\n\t"
        ".irp k," "0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15" "\n\t"
        "add    r5, %[s], #\\k\n\t"
        "mvn    r6, r5\n\t"
        "vmov   d\\k, r5, r6\n\t"
        ".endr\n\t"
        "mov    r5, %[n]\n"
        "1:\n\t"
        "subs   r5, r5, #1\n\t"
        "bne    1b\n\t"
        "mov    %[b], #0\n\t"
        ".irp k," "0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15" "\n\t"
        "vmov   r5, r6, d\\k\n\t"
        "add    r7, %[s], #\\k\n\t"
        "cmp    r5, r7\n\t"
        "addne  %[b], %[b], #1\n\t"
        "mvn    r7, r7\n\t"
        "cmp    r6, r7\n\t"
        "addne  %[b], %[b], #1\n\t"
        ".endr\n\t"
        "vmrs   r5, fpscr\n\t"
        "and    r5, r5, #0x00c00000\n\t"
        "cmp    r5, #0x00c00000\n\t"
        "addne  %[b], %[b], #0x10000\n\t"
        "vmsr   fpscr, r4\n\t"
        : [b] "=&r"(bad)
        : [s] "r"(seed), [n] "r"(spin)
        : "r4", "r5", "r6", "r7", "cc", "memory",
          "d0", "d1", "d2", "d3", "d4", "d5", "d6", "d7",
          "d8", "d9", "d10", "d11", "d12", "d13", "d14", "d15");
    return bad;
}

static volatile float vf_seed = 1.0f;
__attribute__((noinline)) static float calc(void)                 /* compiler-generated VFP code */
{
    float s = 0.0f, x = vf_seed;
    for (int i = 1; i <= 2000; i++) { s += x / (float)i; x = x * 0.9995f + 0.0003f; }
    return s;
}

static char *num(char *p, uint32_t v)
{
    char t[10]; int n = 0;
    do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n) *p++ = t[--n];
    *p = 0; return p;
}
static char *put(char *p, const char *s) { while (*s) *p++ = *s++; *p = 0; return p; }

int app_main(const struct icap_svc *svc)
{
    icap_use(svc);
    icap_clear();
    float ref = calc();
    uint32_t t_show = icap_ticks(), seed = 0x1000;
    char l[48], *p;
    while (!icap_should_stop()) {
        uint32_t b = round_trip(seed, 400000);
        if (b) {
            if (!xf_reg_errors && !xf_fpscr_errors) xf_first_bad = b;
            xf_reg_errors += b & 0xffff;
            xf_fpscr_errors += b >> 16;
        }
        if (calc() != ref) xf_calc_errors++;
        xf_rounds++;
        seed += 0x10;
        icap_sleep_ms(2);
        if (icap_ticks() - t_show >= 1000) {
            t_show = icap_ticks();
            p = put(l, "rounds "); num(p, xf_rounds); icap_set_line(0, l);
            p = put(l, "reg err "); num(p, xf_reg_errors); icap_set_line(1, l);
            p = put(l, "fpscr err "); num(p, xf_fpscr_errors); icap_set_line(2, l);
            p = put(l, "calc err "); num(p, xf_calc_errors); icap_set_line(3, l);
        }
    }
    return 0;
}
