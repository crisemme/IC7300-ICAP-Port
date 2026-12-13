/* SPDX-License-Identifier: MIT
 * IC-7300 feasibility work, 2026. See ../LICENSE. */
#include "resample.h"
#include "resample_coeffs.h"

void icap_resample_reset(icap_resampler *s)
{
    for (unsigned i = 0; i < 97; ++i) s->history[i] = 0;
    s->head = s->step = 0;
    s->clipped = 0;
}

int icap_resample_push(icap_resampler *s, int16_t sample, int16_t *out)
{
    s->history[s->head] = sample;
    unsigned step = s->step;
    s->step = step == 2 ? 0 : step + 1;
    unsigned at = s->head;
    s->head = at == 96 ? 0 : at + 1;
    if (step == 2) return 0;
    /* h[step+2*k] * x[n-k], phase 0:97 taps; phase 1:96 taps.
     * Q30 coefficients include the interpolation gain of 2. int64 prevents
     * overflow even for full-scale PCM and the sum of absolute coefficients. */
    int64_t acc = 0;
    for (unsigned k = step; k < 193; k += 2) {
        acc += (int64_t)icap_fir[k] * s->history[at];
        at = at == 0 ? 96 : at - 1;
    }
    /* Symmetric nearest rounding, ties away from zero; portable signed math. */
    int64_t q = acc >= 0 ? (acc + (INT64_C(1) << 29)) / (INT64_C(1) << 30)
                        : -((-acc + (INT64_C(1) << 29)) / (INT64_C(1) << 30));
    if (q > 32767) { q = 32767; ++s->clipped; }
    if (q < -32768) { q = -32768; ++s->clipped; }
    *out = (int16_t)q;
    return 1;
}
