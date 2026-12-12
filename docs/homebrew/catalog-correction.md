# Catalog flags correction

HB-01–03 / AM-05. The [preserved Finding 001](../findings/001-homebrew-catalog-index-truncation.md) gives all fifteen aliases and the [static reproducer](../findings/001-reproduction.md). The [isolated source candidate](../../patches/homebrew/catalog-index/README.md) supplies application and source verification instructions.

The original Homebrew extended records use 16-bit indices `0x0881–0x088f`. The stock helper's `LDRB` at `0x2003fe28` truncates these to `0x0081–0x008f`. The affected flags address is `0x2018ed48 + index * 20 + 9`; losing `0x800` displaces it backward by `0xA000`, or 40,960 bytes. This defect arises in the extended integration, not in unmodified stock catalog use. Upstream already recognized byte truncation; the project established its flags consequences and implemented the repair.

The patch replaces only the multiply at `0x20041430` with an ELF-symbol-derived A32 BL to `hb_catalog_flags_index`. The naked three-instruction thunk loads the original row's halfword at `[r1,#2]`, returns index times five in r0 and resumes the unchanged multiply-by-four/address path. It changes no callee-saved registers, stack frame or condition flags. The consumer already saved its caller LR. Other consumers and low records retain their behavior.

The existing sentinel guard executes before the thunk. A future index sharing the sentinel low byte can still be rejected before reaching the correction; this is not a general 16-bit catalog redesign.

## Chronology and exact inclusion

December 10: independent GNU review recorded at 20:22 CET; CP3A closed at 21:40; CP3B candidate and patch timestamps are 21:45 and 21:47. The first tracked downstream inclusion, `72b94c7`, also bundles later ABI/window/spectrum work and is unsuitable as the isolated correction. Recorded ICAP implementation follows this initial repair.

Frozen MD4 loader `db4a4df31e6227f33e126334b20405fc6fe04634` contains the exact same 12-byte thunk as CP3B. CP3B target `0x20600868` moves to `0x20601cd8` in MD4; call site stays `0x20041430`. Targets must be derived from symbols, not copied between builds.

STATIC VERIFIED: aliases, arithmetic, patch and frozen inclusion. QEMU VERIFIED: CP3B boot, loaded branch/thunk and SD menu entry. The three attempted detailed runs stopped respectively before flags assertions, on debugger synchronization and on an MI controller error. Integrated MD4 application use adds broad coverage but does not close standalone per-row testing. All 15 flags paths, 14-app picker, stock/sentinel runtime matrix and complete register preservation remain NOT TESTED as a complete standalone suite. No specific physical catalog malfunction or repair has been demonstrated.
