/* SPDX-License-Identifier: MIT
 * IC-7300 feasibility work, 2026. See ../LICENSE. */
#ifndef ICAP_RESAMPLE_H
#define ICAP_RESAMPLE_H
#include <stdint.h>

/* Rational 2/3 FIR, 12000 -> 8000 Hz. Zero history on reset; 4 ms delay.
 * Output at ticks 0,3,6,... on a conceptual 24 kHz grid. State survives reads.
 * No allocation, floating point or I/O. Call only from the app coroutine. */
typedef struct {
    int16_t history[97];
    unsigned head, step;
    uint32_t clipped;
} icap_resampler;
void icap_resample_reset(icap_resampler *s);
/* One input sample produces zero or one output. Returns 1 when *out is valid. */
int icap_resample_push(icap_resampler *s, int16_t sample, int16_t *out);
#endif
