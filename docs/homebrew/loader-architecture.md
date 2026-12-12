# Loader architecture and audit

Jeskko's Homebrew ABI 4 loader hooks native idle, input and RX paths, scans FAT applications, reads in 64 KiB chunks and enters an app on the UI thread with cooperative handling. The picker borrows a native list screen and supports up to 14 applications. These mechanisms predate this project.

The inherited memory layout is loader `0x20600000`, app region `0x20610000–0x20710000` (1 MiB), GR3 buffers `0x20710000` / `0x20750000`, SDK heap `0x20790000–0x20800000`. loader analysis independently traced Thumb allocation bounds, hook register liveness, LR/stack handling and ARM/Thumb signatures. Runtime MMU samples showed SDK RAM identity-mapped, cacheable and executable; marker preservation was observed. This is scoped evidence, not proof of a permanent whole-system reservation.

The pre-UI software floating-point baseline review separately examined boot decompression, RAM placement, ISR changes and RTX relocation. Firmware literal scans and call-site inspection are STATIC VERIFIED controls, but cannot prove absence of all future collisions. A later owner-reported boot supports the exercised paths only.

Residual concerns identified in loader analysis include query calling convention, allocation boundaries, absence of an explicit loader `g_read_actual <= want` guard and lack of a hard inherited loader linker ceiling. standalone catalog correction corrects none of these. The firmware verification tool in the frozen baseline checks the saved loader fits its window; that check is distinct from a linker guard.

Source evidence: pinned Homebrew `sdk/loader/{loader.c,build.py,loader.ld}`, `sdk/runtime/app.ld`, `sdk/include/hb/abi.h`; loader analysis stack and MMU probes. See [memory history](../research/memory-and-addressing.md), [ABI extensions](../architecture/loader-abi.md), and [cache ordering](../findings/003-instruction-cache-ordering.md).
