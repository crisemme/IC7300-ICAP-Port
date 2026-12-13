# Native DECODE and spectrum integration

SQ6EMM pioneered ICAP native DECODE text, HOLD and audio-scope integration, including marker suppression. Icom supplies the native screen, FFT and decimation. This project implements IC-7300 ownership, hooks and restoration.

The selected decoder owns the DECODE screen and title. Runtime queues output and drains one CR-framed line per UI pass, respecting HOLD; it does not render from the app task. Queue exhaustion drops/counts lines. At first decoder start the loader saves the stock ring and HOLD state, then clears DECODE. Once decoder ownership ends and the app has exited, the loader restores the saved contents and HOLD and advances the stock clear generation to refresh the display. Apps launched as generic windows do not write into native DECODE.

RTTY mark/space overlays are suppressed only during application ownership. TX MEM is refused in that context, though its key remains visible and is not greyed out. This is a scoped UI interlock, not a global TX disable or exhaustive RF safety proof. RTTY and stock handling remain available outside the owned context.

Three native scope call-site wrappers read the stock 48 kHz PCM queue through an independent private cursor, avoiding consumption of the normal stock reader. Native decimation and FFT remain unchanged. The CW full-resolution display bounds are centered on live native CW PITCH. This path is separate from the 8 kHz app audio bridge. The decoder-only `@MODECFG` exposes limited defaults (`sub=-`, `pskr=0`), selected name, optional `pitch` and generation.

STATIC VERIFIED in loader `hb_spec_active/hb_spec_read_private/hb_spec_marker_skip/hb_decode_txmem` and runtime `ui_native.c:icc_decode`. QEMU DECODE UI **9/9**, spectrum **9/9**, pitch **5/5**, launch **20/20**. Physical native UI and stock scope/waterfall are owner reported; individual decoder-scope/pitch/interlock sweeps remain NOT TESTED. SQ6EMM-style tuning-bar parity is unresolved.
