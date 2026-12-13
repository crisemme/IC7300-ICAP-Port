/* SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
 * SKDIAG: hardware throughput probe for SKIM on the IC-7300 (MD4 ABI, generic window app).
 * Measures, once a second, with icap_ticks() (ms) only:
 *   A (30 s)  acquisition only: SKIM's own read loop (160-sample reads, 5 ms sleep when empty)
 *   B (90 s)  same loop + the unmodified SKIM decoder (cwdec.c, SKIM.CFG defaults: multi,
 *             8 channels, threshold, 250-2500 Hz, 20 wpm) on the live audio
 *   at start  soft-float micro-benchmark (the app ABI is -mfloat-abi=soft)
 * Window rows + C:\homebrew\SKDIAG\SKDIAG.LOG (one CSV line per second).
 * No firmware access, no timers, no extra threads: the measurement costs a few integer ops. */
#include "icap.h"
#include "icap_compat.h"
#include "cwdec.h"

static char *s_put(char *p, const char *s) { while (*s) *p++ = *s++; *p = 0; return p; }
static char *s_num(char *p, uint32_t v)
{
    char t[10]; int n = 0;
    do { t[n++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (n) *p++ = t[--n];
    *p = 0; return p;
}
static int log_fd = -1;
static void log_line(const char *s)
{
    if (log_fd < 0) return;
    uint32_t n = 0; while (s[n]) n++;
    icap_write(log_fd, s, n);
}

/* soft-float micro-benchmark: ns per (fmul + fadd) pair, and per integer mul+add pair */
static volatile float vf_a = 1.000123f, vf_b = 0.5f;
static volatile int32_t vi_a = 3, vi_b = 7;
static uint32_t bench_float(uint32_t n)
{
    float a = vf_a, b = vf_b, x = 1.0f;
    uint32_t t0 = icap_ticks();
    for (uint32_t i = 0; i < n; i++) { x = x * a + b; if (x > 1.0e6f) x = 1.0f; }
    uint32_t dt = icap_ticks() - t0;
    vf_b = x;
    return dt;
}
static uint32_t bench_int(uint32_t n)
{
    int32_t a = vi_a, b = vi_b, x = 1;
    uint32_t t0 = icap_ticks();
    for (uint32_t i = 0; i < n; i++) { x = x * a + b; if (x > 1000000) x = 1; }
    uint32_t dt = icap_ticks() - t0;
    vi_b = x;
    return dt;
}

int app_main(const struct icap_svc *svc)
{
    icap_use(svc);
    icap_clear();
    icap_set_line(0, "SKDIAG: benchmark...");
    log_fd = icap_open("SKDIAG.LOG", ICAP_O_WRITE);
    char l[96], *p;

    const uint32_t NB = 200000;
    uint32_t tf = bench_float(NB), ti = bench_int(NB);
    p = s_put(l, "fmul+fadd ns "); p = s_num(p, tf * 1000000u / NB);      /* ms*1e6/N = ns */
    p = s_put(p, "  int ns "); s_num(p, ti * 1000000u / NB);
    icap_set_line(6, l);
    p = s_put(l, "# bench: N="); p = s_num(p, NB); p = s_put(p, " float_ms="); p = s_num(p, tf);
    p = s_put(p, " int_ms="); p = s_num(p, ti);
    p = s_put(p, " audio_rate="); p = s_num(p, (uint32_t)icap_audio_rate()); s_put(p, "\r\n");
    log_line(l);
    log_line("# t_s,phase,samples_12k,samples_8k,reads,max_read_gap_ms,overruns_tot,gaps_tot,"
             "busy_ms,max_block_ms,chars\r\n");

    cwd_t *d = (cwd_t *)icap_heap();
    int have_dec = d && icap_heap_size() >= sizeof(cwd_t);
    if (have_dec) {
        cwd_cfg_t c; cwd_default_cfg(&c);
        c.mode = CWD_MODE_MULTI; c.detector = CWD_DET_THRESHOLD; c.max_channels = 8;
        c.tone_min_hz = 250.0f; c.tone_max_hz = 2500.0f; c.tone_fixed_hz = 0.0f; c.wpm_init = 20.0f;
        cwd_init(d, &c);
    } else {
        icap_set_line(5, "no heap for the decoder: phase B off");
    }

    static int16_t buf[160];
    char txt[CWD_OUT];
    const struct icap_compat_diagnostics *st = icap_compat_stats();
    uint32_t t_start = icap_ticks(), t_sec = t_start, t_last_read = t_start;
    uint32_t s12_prev = st->samples_12k, s8_prev = st->samples_8k;
    uint32_t reads = 0, max_gap = 0, busy = 0, max_blk = 0, chars = 0, sec = 0;
    uint32_t sum_busy_b = 0, sum_s8_b = 0, ovr_b0 = 0, gaps_b0 = 0, max_blk_b = 0, max_gap_b = 0;
    int phase = 0;      /* 0 = A, 1 = B, 2 = done */

    while (!icap_should_stop()) {
        int n = icap_audio_read(buf, 160);
        uint32_t now = icap_ticks();
        if (n == ICAP_E_OVERRUN) continue;
        if (n < 0) { icap_sleep_ms(50); continue; }
        if (n == 0) {
            icap_sleep_ms(5);
        } else {
            reads++;
            if (now - t_last_read > max_gap) max_gap = now - t_last_read;
            t_last_read = now;
            if (phase == 1 && have_dec) {
                uint32_t t0 = icap_ticks();
                unsigned mask = cwd_process(d, buf, n);
                uint32_t dt = icap_ticks() - t0;
                busy += dt; if (dt > max_blk) max_blk = dt;
                for (int k = 0; k < cwd_channels(d); k++)
                    if (mask & (1u << k)) { int m = cwd_take(d, k, txt, sizeof txt); if (m > 0) chars += (uint32_t)m; }
                icap_yield();
            }
        }
        now = icap_ticks();
        if (phase < 2 && now - t_sec >= 1000u) {
            sec++;
            uint32_t s12 = st->samples_12k - s12_prev, s8 = st->samples_8k - s8_prev;
            s12_prev = st->samples_12k; s8_prev = st->samples_8k;
            p = s_num(l, sec); p = s_put(p, phase ? ",B," : ",A,");
            p = s_num(p, s12); *p++ = ','; p = s_num(p, s8); *p++ = ','; p = s_num(p, reads); *p++ = ',';
            p = s_num(p, max_gap); *p++ = ','; p = s_num(p, st->lost_12k); *p++ = ',';
            p = s_num(p, st->gap_blocks_48k); *p++ = ','; p = s_num(p, busy); *p++ = ',';
            p = s_num(p, max_blk); *p++ = ','; p = s_num(p, chars); s_put(p, "\r\n");
            log_line(l);
            p = s_put(l, phase ? "B decoder  t=" : "A acquire  t="); s_num(p, sec); icap_set_line(0, l);
            p = s_put(l, "12k/s "); p = s_num(p, s12); p = s_put(p, "  8k/s "); s_num(p, s8); icap_set_line(1, l);
            p = s_put(l, "reads/s "); p = s_num(p, reads); p = s_put(p, "  max gap ms "); s_num(p, max_gap); icap_set_line(2, l);
            p = s_put(l, "overruns "); p = s_num(p, st->lost_12k); p = s_put(p, "  gaps48k "); s_num(p, st->gap_blocks_48k); icap_set_line(3, l);
            if (phase == 1) {
                p = s_put(l, "busy ms/s "); p = s_num(p, busy); p = s_put(p, "  max blk ms "); s_num(p, max_blk); icap_set_line(4, l);
                p = s_put(l, "chars "); s_num(p, chars); icap_set_line(5, l);
                sum_busy_b += busy; sum_s8_b += s8; if (max_blk > max_blk_b) max_blk_b = max_blk;
                if (max_gap > max_gap_b) max_gap_b = max_gap;
            }
            reads = 0; max_gap = 0; busy = 0; max_blk = 0; t_sec = now;
            if (phase == 0 && sec == 30) { phase = 1; ovr_b0 = st->lost_12k; gaps_b0 = st->gap_blocks_48k; }
            else if (phase == 1 && sec == 120) {
                phase = 2;
                /* load = decoder ms per second of audio actually delivered (8000 samples = 1 s) */
                uint32_t audio_ms = sum_s8_b / 8u + 1u;
                p = s_put(l, "B: load% "); p = s_num(p, sum_busy_b * 100u / audio_ms);
                p = s_put(p, " ovr+"); p = s_num(p, st->lost_12k - ovr_b0);
                p = s_put(p, " gaps+"); s_num(p, st->gap_blocks_48k - gaps_b0);
                icap_set_line(7, l);
                char m[128];
                p = s_put(m, "# summary B: load% "); p = s_num(p, sum_busy_b * 100u / audio_ms);
                p = s_put(p, " max_block_ms "); p = s_num(p, max_blk_b);
                p = s_put(p, " max_read_gap_ms "); p = s_num(p, max_gap_b);
                p = s_put(p, " overruns+ "); p = s_num(p, st->lost_12k - ovr_b0);
                p = s_put(p, " gaps+ "); p = s_num(p, st->gap_blocks_48k - gaps_b0);
                p = s_put(p, " chars "); p = s_num(p, chars); s_put(p, "\r\n");
                log_line(m);
                if (log_fd >= 0) { icap_close(log_fd); log_fd = -1; }
                icap_set_line(0, "DONE - STOP to exit");
            }
        }
    }
    if (log_fd >= 0) icap_close(log_fd);
    return 0;
}
