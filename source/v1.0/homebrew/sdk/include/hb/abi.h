/* Homebrew loader <-> app ABI (v5).
 *
 * The loader (sdk/loader/, flashed once as part of a modified body.bin) reads APP.BIN from the
 * SD card into HB_APP_REGION, checks its header, and calls header->entry(api) on the UI thread
 * (main_idle_loop's context -- the same thread that renders the screen and processes touches).
 *
 * An app that needs to keep running after entry() returns sets api->idle_hook: the loader then
 * calls it once per main_idle_loop pass until the app clears it again. While idle_hook is set the
 * app counts as resident, and the loader refuses to load another APP.BIN over it.
 *
 * An app that wants the touchscreen and keys to itself sets api->input_grab: the loader then
 * skips the firmware's own touch/key handling (ui_input_poll_tick) while keeping its key
 * shadow in sync, so nothing the app sees reaches the screen underneath. The dials are not
 * grabbed.
 *
 * An app that wants the receiver's audio sets api->audio_hook (v4): the loader calls it with
 * every 36-sample block of DX_REC L -- the demodulated RX audio at 48 kHz, before AF gain
 * (notes/dsp-protocol.md) -- right after the firmware has queued the same block for its own
 * reader. It is called from the 250 us system-tick ISR (ssif0_rx_pump_dx_rec), 1333 times a
 * second: copy the samples and return; no firmware calls, no floating point, no waiting. The
 * loader clears it once the app is gone. hb/audio.h wraps it.
 *
 * v5 (IC-7300 ICAP runtime) adds two loader services, both used from the UI thread:
 *  - spectrum_decoder: while an app keeps it nonzero, the stock audio spectrum of the DECODE
 *    screen is fed from the same DX_REC L queue (48 kHz, native 1:8 decimation and FFT), read
 *    through a private cursor that never touches the firmware's own readers, and the spectrum
 *    gate treats the current mode as RTTY. The loader clears it once the app is gone.
 *  - a native app window: show_window() borrows the same stock list screen as the picker and
 *    shows a title, HB_WIN_LINES text rows and one action row (e.g. STOP). Texts are copied
 *    into loader memory, so nothing points into the app once it is gone. Leaving the screen
 *    (EXIT) restores the stock screen and sets HB_WIN_EV_HIDDEN; tapping the action row sets
 *    HB_WIN_EV_ACTION. The app clears window_event after reading it.
 *
 * Apps don't normally touch any of this directly -- sdk/runtime/ builds the header and drives
 * idle_hook for them (see hb/app.h).
 */
#ifndef HB_ABI_H
#define HB_ABI_H

#define HB_ABI_VERSION      6u      /* v6: launch_mode; v5: spectrum_decoder, native window; v4: audio_hook; v3: 1 MB region */
#define HB_ABI_MIN_APP      5u      /* oldest app ABI the loader still runs (v5 apps never see v6 fields) */
#define HB_APP_MAGIC        0x31304248u     /* "HB01" */

/* The homebrew RAM map (v3). 0x20600000-0x207fffff is ordinary cached, executable RAM that
 * the firmware never uses: its own RAM ends with the mode stacks at 0x205dcf60, and a marker
 * sweep plus a static trace found nothing of it above that (notes/memory-map.md). The loader
 * itself sits at 0x20600000.
 *
 *   0x20610000  HB_APP_REGION   1 MB: the app image (code + data + bss + stack)
 *   0x20710000  HB_FB0          two 480x272 RGB565 framebuffers for sdk/runtime/gfx.c
 *   0x20750000  HB_FB1
 *   0x20790000  HB_HEAP         448 KB: hb_malloc() (sdk/runtime/heap.c)
 *   0x20800000  HB_HEAP_END     (above: execute-never, then firmware page tables and GPU RAM)
 */
#define HB_APP_REGION       0x20610000u
#define HB_APP_REGION_SIZE  0x00100000u     /* 1 MB */
#define HB_FB0              0x20710000u
#define HB_FB1              0x20750000u     /* each 480*272*2 = 0x3fc00 bytes */
#define HB_HEAP             0x20790000u
#define HB_HEAP_END         0x20800000u

/* Firmware build the loader was built for -- the runtime refuses to run against any other,
 * since hb/firmware.h's addresses are only valid for this one. */
#define HB_FW_142           0x0142u

#ifndef __ASSEMBLER__
#include <stdint.h>

struct hb_app_header {          /* first 16 bytes of APP.BIN, at HB_APP_REGION */
    uint32_t magic;             /* HB_APP_MAGIC */
    uint32_t abi_version;       /* HB_ABI_VERSION the app was built against */
    uint32_t entry;             /* void entry(struct hb_loader_api *) -- absolute address */
    uint32_t image_end;         /* end of the app's RAM footprint (incl. bss + stack) */
};

#define HB_WIN_LINES        8
#define HB_WIN_TEXT         48      /* bytes per row, including NUL */
#define HB_WIN_EV_ACTION    1u      /* the action row was tapped */
#define HB_WIN_EV_HIDDEN    2u      /* the user left the window (EXIT or another screen) */

struct hb_window {
    const char *title;                  /* screen title */
    const char *lines[HB_WIN_LINES];    /* NULL or "" = blank row */
    const char *action;                 /* label of the action row, e.g. "STOP"; NULL = none */
};

struct hb_loader_api {
    uint32_t abi_version;               /* HB_ABI_VERSION */
    uint32_t fw_build;                  /* HB_FW_142 */
    void (*volatile idle_hook)(void);   /* app-owned: called every main_idle_loop pass if set */
    volatile uint32_t input_grab;       /* app-owned: nonzero = firmware ignores touch/keys */
    /* app-owned (v4): called from the tick ISR with each 36-sample 48 kHz RX-audio block */
    void (*volatile audio_hook)(const int16_t *samples, uint32_t n);
    /* v5 */
    volatile uint32_t spectrum_decoder;                 /* app-owned: nonzero = native scope on */
    int (*show_window)(const struct hb_window *w);      /* loader-owned; 0 = shown */
    void (*refresh_window)(const struct hb_window *w);  /* loader-owned; update texts in place */
    void (*hide_window)(void);                          /* loader-owned */
    volatile uint32_t window_event;                     /* loader-set HB_WIN_EV_*, app clears */
    /* v6 -- appended only; valid only when abi_version >= 6. A v6 app is refused by a v5 loader
     * (header abi_version check) and its runtime also refuses api->abi_version < 6. */
    volatile uint32_t launch_mode;      /* loader-set before entry: 0 = not started by a decoder mode
                                         * (Apps menu); 1..HB_META_MODES = slot + 1 in the app's own
                                         * mode table (BIN trailer = runtime options, same order) */
};

typedef void (*hb_app_entry_fn)(struct hb_loader_api *api);
#endif

#endif
