# ICAP service adaptation

SQ6EMM designed the ICAP service table, capability probing and virtual-file conventions. The project implements IC-7300-specific bindings in runtime `src/{compat,stock142,files,ui_native}.c` at v1.0 runtime `a7c1b1044e7c115b2f935fa79dfe4ac8fec5b516`.

The adapter identifies itself as `radio_id=0x7300`, checks stock firmware signatures and supplies a 384 KiB application heap. Heap bounds and stack use are reported through memory diagnostics. Task sleep/yield use stock RTX delays; ticks use the Homebrew millisecond clock. Radio state and frequency are read from selected native 1.42 services and shared state. Native UI callbacks are queued or serviced on the UI thread, not rendered from the app task.

File wrappers implement open/read/write/close/remove with four descriptors and restricted 8.3 leaf names. Writes truncate by closing/removing an existing file before creation. Virtual files expose `@FREQ`, `@MYCALL`, empty `@MYLOC`, and decoder-start-only `@MODECFG` with limited defaults, optional live `pitch=<Hz>` and generation tracking. They do not reproduce the whole IC-705 settings environment.

TX and networking service slots are NULL. SDK capability wrappers handle their absence: generally `ICAP_E_NOSYS`, with `net_error()` returning 0, `tx_end()` a no-op and `tx_available()` 0. Unsupported virtual names return `ICAP_E_NAME`. Native stock TX remains separate and was observed physically.

STATIC VERIFIED against the pinned service initializer and wrappers; QEMU VERIFIED on exercised HELLO, XFIO and decoder paths. Hardware evidence covers the reported SKIM operations. An occasional `ICAP_E_IO` was recorded on earlier builds and has yet to be confirmed on v1.0. [Practical service matrix](../porting/service-compatibility.md).
