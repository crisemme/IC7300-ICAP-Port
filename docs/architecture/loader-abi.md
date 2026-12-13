# Loader ABI, packaging and decoder registry

**Homebrew ABI versions** are distinct from SQ6EMM **ICAP ABI versions**. The pinned ICAP SDK uses its own ABI 3 service contract. Matching numbers do not imply binary compatibility.

| Homebrew version | Provenance and behavior |
| --- | --- |
| 4 | Jeskko baseline: HB01 transport and cooperative app execution |
| 5 | Project native windows: `spectrum_decoder` and native app window interface |
| 6 | Project decoder integration: appended `launch_mode`, validated decoder context |

The frozen baseline’s Homebrew ABI 6 loader accepts v5/v6 applications and rejects earlier incompatible headers. This does not claim that a v5 loader runs every v6 binary or that IC-705 APP binaries load. ABI 4 FUJIKO is a historical separate demo.

Native windows borrow the list screen, copy title/lines/actions into loader storage, expose STOP/EXIT and restore stock view. Native-window static text and exit/restore were QEMU VERIFIED; live redraw failed in the cooperative implementation and cooperative slices were slow. Native DECODE became the decoder presentation path with background execution. Arbitrary live widget support is not established.

The v1.0 manifest builder generates app options and BIN metadata together. It validates HB01 magic, ABI 6, aligned entry and image bounds, unresolved symbols and VFP instruction placement. Its 64-byte v2 trailer stores mode slots, RF policy and CRC32. With at least one configured DECODE title, v3 adds a 128-byte CRC-bearing extension immediately before the base trailer. The loader reads the file tail before execution. Titles display up to 11 printable ASCII characters.

At boot the loader reads up to 192 bytes from each candidate file tail in one read, validates trailer version, range and mapping, then registers decoder modes. Launch slot 1–4 maps to the same runtime table; zero means ordinary app context. Invalid runtime slot/table relationships are refused. KEEP without RF declarations remains menu-only under the tested policy.

Evidence: pinned `sdk/include/hb/{abi,appmeta}.h`, `loader.c:scan_decoders/run_app`, builder `append_meta/manifest_modes`, `src/compat.c:launch_mode`. STATIC VERIFIED; QEMU appmeta **7/7**, ABI6 **5/5**. [Manifest reference](../porting/manifest-reference.md), [MODE policy](native-mode-integration.md).
