/* SPDX-License-Identifier: MIT
 * IC-7300 feasibility work, 2026. See ../LICENSE.
 * Integer IEEE binary32 square root, round to nearest/even. No VFP, libm,
 * errno, allocation or FP environment access. The decoder guards x > 0.
 * This freestanding shim does not implement hosted errno/exception flags. */
#include <stdint.h>
_Static_assert(sizeof(float) == 4, "IEEE binary32 required");
float sqrtf(float x)
{
    union { float f; uint32_t u; } v = { .f = x };
    uint32_t a = v.u & UINT32_C(0x7fffffff);
    if (a == 0) return x;  /* preserve signed zero */
    if (a > UINT32_C(0x7f800000)) { v.u |= UINT32_C(0x00400000); return v.f; }
    if (v.u >> 31) { v.u = UINT32_C(0x7fc00000); return v.f; }
    if (a == UINT32_C(0x7f800000)) return x;
    int exponent = (int)(a >> 23) - 127;
    uint32_t mantissa = a & UINT32_C(0x7fffff);
    if (a >> 23) mantissa |= UINT32_C(0x800000);
    else {
        exponent = -126;
        while (mantissa < UINT32_C(0x800000)) { mantissa <<= 1; --exponent; }
    }
    if (exponent % 2) { mantissa <<= 1; --exponent; }
    uint64_t remainder = (uint64_t)mantissa << 23, root = 0;
    for (uint64_t bit = UINT64_C(1) << 46; bit; bit >>= 2) {
        if (remainder >= root + bit) {
            remainder -= root + bit;
            root = (root >> 1) + bit;
        } else root >>= 1;
    }
    /* remainder=N-floor(sqrt(N))^2. The half-way boundary has fractional
     * part 1/4, so an integer N cannot give a tie. */
    if (remainder > root) ++root;
    int out_exp = exponent / 2 + 127;
    if (root == (UINT32_C(1) << 24)) { root >>= 1; ++out_exp; }
    v.u = ((uint32_t)out_exp << 23) | ((uint32_t)root & UINT32_C(0x7fffff));
    return v.f;
}
