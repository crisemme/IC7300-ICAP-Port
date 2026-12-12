<a id="frozen-md4-manifest-reference"></a>

# IC7300-ICAP-Port application manifest reference

This documents the application builder schema in the first hardware-validated experimental baseline (internal identifier `icap-beta1-md4`), not a separate public application standard. The builder and compatibility runtime sources are not distributed here.

IC-05 / IC-09 / IC-13. This schema is derived from pinned `build_icap_app.py:main/manifest_modes/append_meta`, not its older ABI-v5 docstring. The application builder emits **Homebrew ABI 6**. No FPU configuration field is part of this reference.

| Field | Required / default | Implemented effect |
| --- | --- | --- |
| `name` | Required | Uppercased alphanumeric BIN stem, length 1–8 |
| `title` | Required | Runtime window/app name |
| `directory` | Required | Native SD app directory; e.g. `C:\homebrew\HELLO` in the decoded JSON string |
| `sources` | Required | List of application C paths; relative to manifest unless absolute |
| `background` | Optional, false | Background/EXIT policy and metadata flag |
| `stack` | Optional, 16384 | App RTX stack bytes; runtime aligns to 8, accepts 4096–0xfff8; bootstrap stack is separately fixed at 8192 |
| `defines` | Optional, empty list | Extra compiler `-D` values |
| `include` | Optional, empty list | Include directories resolved relative to manifest |
| `decoder_mode` | Optional, absent/null | Single registered decoder name |
| `keep_radio_mode` | Optional, false | Single mode uses `keep` rather than default `usbd`; invalid without a single decoder |
| `rf_compat` | Optional, empty | Single-mode native RF compatibility names |
| `rf_activate` | Optional, none | Single-mode activation target; must belong to compatibility set |
| `decoder_modes` | Optional, absent | Alternative list of up to four objects; cannot combine with truthy single-mode settings |
| `credit` | Optional, absent | First queued DECODE line on decoder start |
| `patches` | Optional, empty list | Objects with absolute `root` and manifest-relative/absolute `file`; patches copied sources, not upstream checkout |
| `_note` | Optional | Human annotation, ignored by build logic |

Each `decoder_modes` object requires `name`, defaults `radio_mode` to `usbd`, and optionally supplies `rf_compat` / `rf_activate`. Names are unique and match `[A-Z0-9_-]{1,4}`. Radio policy accepts only `keep` or `usbd`.

Accepted RF names: LSB, USB, CW, CW-R, RTTY, RTTY-R, AM, FM, LSB-D, USB-D, AM-D, FM-D. `usbd` constrains compatibility and activation to USB-D (defaulted automatically); conflicting declarations are rejected. `keep` without RF declarations prints a warning and remains Apps-menu-only rather than entering the native MODE cycle. These names encode compatibility policy; they do not enable new radio capabilities.

Minimal HELLO manifest, derived from the validated fixture with portable source location substituted:

```json
{
  "name": "HELLO",
  "title": "HELLO",
  "directory": "C:\\homebrew\\HELLO",
  "background": false,
  "stack": 4096,
  "sources": ["../upstream-sdk/examples/hello/hello.c"]
}
```

SKIM decoder declaration, excerpt from the validated manifest:

```json
{
  "decoder_mode": "SKIM",
  "keep_radio_mode": true,
  "rf_compat": ["CW", "CW-R"],
  "rf_activate": "CW",
  "background": true,
  "stack": 16384,
  "credit": " EA5JLJ skimmer 7300 porting by IZ0IEN"
}
```

The SKIM excerpt must be combined with required fields and its six upstream sources; it is not a complete build manifest. Its actual patch declaration uses `root` set to the absolute location of the licensed SKIM source checkout and `file` equal to `skim/skim-pitch-modecfg.patch` relative to the manifest. The patch itself is not distributed in this repository. For example, a user-selected `/path/to/skim-ic705` root is a value to replace, not a project download location.

The application builder copies C/H files from a patch root into `<out>/patched` and applies `patch -p1 --forward --batch`, redirecting corresponding source inputs. That temporary directory is recreated per patch declaration: do not infer general multi-root patch composition. The builder records patch and compiled-input SHA-256 values in `build.json`, emits one mode table for runtime and trailer, and validates header, bounds and CRC-bearing metadata. See [ABI details](../architecture/loader-abi.md).
