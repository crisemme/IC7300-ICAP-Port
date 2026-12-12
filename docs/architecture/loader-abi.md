# Loader ABI, packaging and decoder registry

**Homebrew ABI versions** are distinct from SQ6EMM **ICAP ABI versions**. The pinned ICAP SDK uses its own ABI 3 service contract. Matching numbers do not imply binary compatibility.

| Homebrew version | Provenance and behavior |
| --- | --- |
| 4 | Jeskko baseline: HB01 transport and cooperative app execution |
| 5 | Project native windows: `spectrum_decoder` and native app window interface |
| 6 | Project decoder integration: appended `launch_mode`, validated decoder context |

The frozen baseline’s Homebrew ABI 6 loader accepts v5/v6 applications and rejects earlier incompatible headers. This does not claim that a v5 loader runs every v6 binary or that IC-705 APP binaries load. ABI 4 FUJIKO is a historical separate demo.

Native windows borrow the list screen, copy title/lines/actions into loader storage, expose STOP/EXIT and restore stock view. Native-window static text and exit/restore were QEMU VERIFIED; live redraw failed in the cooperative implementation and cooperative slices were slow. Native DECODE became the decoder presentation path with background execution. Arbitrary live widget support is not established.

The initial software floating-point source builder generates runtime mode options and BIN metadata from one manifest. It validates HB01 magic `0x31304248`, ABI 6, aligned in-range entry, image end below `0x20710000`, unresolved symbols and soft-float instruction checks. These soft-float checks describe the initial builder, not the accelerated build configuration. It appends a 64-byte metadata trailer: magic `0x314d4248`, version 2, length, flags, four mode slots, stored image length, RF masks/activation and CRC32. The trailer starts at `__hb_load_end`, lies within the zeroed BSS/image allocation, and is inspected from the file before execution.

At boot the loader scans trailers using file-size-minus-64 seek, validates version, range and mapping, then registers decoder modes. Launch slot 1–4 maps to the same runtime table; zero means ordinary app context. Invalid runtime slot/table relationships are refused. KEEP without RF declarations remains menu-only under the tested policy.

Evidence: pinned `sdk/include/hb/{abi,appmeta}.h`, `loader.c:scan_decoders/run_app`, builder `append_meta/manifest_modes`, `src/compat.c:launch_mode`. STATIC VERIFIED; QEMU appmeta **7/7**, ABI6 **5/5**. [Manifest reference](../porting/manifest-reference.md), [MODE policy](native-mode-integration.md).
