/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 IZ0IEN. Source API: Dawid SQ6EMM, see LICENSE.icap. */
#ifndef ICAP_COMPAT_H
#define ICAP_COMPAT_H
#include "icap.h"
#include <stdbool.h>
/* Source compatibility only: rebuild every app for the Homebrew soft-float ABI (loader v5).
 * No ICAP .APP binary loading, no TX services (tx_* NULL -> ICAP_E_NOSYS). All callbacks run in the app
 * coroutine. A supplied diagnostic source MUST return mono int16 at 12000 Hz. */
typedef int (*icap_compat_source)(int16_t *pcm, int capacity, void *ctx);
struct icap_compat_mode {      /* = ICAP struct icap_mode_decl: name <= 4 chars, radio mode */
    char name[6];
    uint8_t radio_mode;        /* 0 = keep (ICAP_RMODE_KEEP), 1 = USB-D (ICAP_RMODE_USBD) */
};
struct icap_compat_options {
    const char *name;
    const char *app_directory; /* absolute SD path, e.g. C:\\homebrew */
    bool background;           /* EXIT hides the window, the app keeps running */
    const char *decoder_mode;  /* first registered decoder mode (ICAP header ext), NULL = none */
    bool keep_radio_mode;      /* decoder mode does not change the RF mode (SQ6EMM "keep") */
    uint32_t stack_bytes;      /* app task stack (packer --stack) */
    const struct icap_compat_mode *modes; /* all registered modes (<= 4), same table as the */
    unsigned mode_count;                  /* BIN metadata trailer the loader reads (builder) */
    bool demo;
    icap_compat_source demo_read;
    void (*demo_reset)(void *ctx);
    void *demo_context;
};
struct icap_compat_rx_settings {
    uint16_t cw_pitch_hz;
    uint8_t cw_reverse, filter_number, filter_width_code, mode_native;
};
struct icap_compat_diagnostics {
    uint32_t samples_12k, samples_8k, lost_12k, gap_blocks_48k;
    uint32_t resample_clipped, busy_ms, longest_block_ms, active_decoders;
    uint32_t stack_used, io_errors;
    int last_error;
    uint32_t decode_dropped;    /* DECODE lines dropped: queue full (UI behind or HOLD) */
    uint32_t app_state;         /* ICC_APP_* lifecycle (contract 7.2), mirrors icc_app_state */
};
int icap_compat_start(const struct icap_compat_options *options);
const struct icap_svc *icap_compat_services(void);
void icap_compat_finish(void);
bool icap_compat_is_demo(void);
uint32_t icap_compat_audio_generation(void);
int icap_compat_rx_settings(struct icap_compat_rx_settings *s);
void icap_compat_measure(uint32_t samples, uint32_t busy_ms, unsigned active);
const struct icap_compat_diagnostics *icap_compat_stats(void);
/* No receiver context switch or fake call/location data. A virtual file can
 * report ICAP_E_NOSYS when no corresponding stock datum has been verified. */
#endif
