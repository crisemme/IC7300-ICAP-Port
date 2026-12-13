<a id="application-manifest-reference"></a>

# IC7300-ICAP-Port application manifest reference

This is the v1.0 manifest schema for the [developer source archive](../../README.md#developers-and-researchers--explore-and-build).

The builder emits **Homebrew ABI 6** and metadata version 2 or 3.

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
| `decoder_title` | Optional, default derived from decoder name | Single decoder only. 1–11 printable ASCII characters for native DECODE, emitting trailer v3 |
| `fpu` | Optional, soft float | `vfpv3-d16` uses softfp for app sources only |
| `patches` | Optional, empty list | Objects with manifest-relative or absolute `root` and `file`; applies to copies of upstream sources |
| `_note` | Optional | Human annotation, ignored by build logic |

Each `decoder_modes` object requires `name`, defaults `radio_mode` to `usbd`, and optionally supplies `rf_compat`, `rf_activate` and `title` (same title constraints). Use per-entry titles with `decoder_modes`. The builder rejects the old `credit` key. Names are unique and match `[A-Z0-9_-]{1,4}`. Radio policy accepts only `keep` or `usbd`.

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
  "decoder_title": "SKIM fork",
  "fpu": "vfpv3-d16"
}
```

The full `compat/apps/skim.json` in the developer archive lists six upstream sources and declares the patch with `root` set to `../../skim` and `file` set to `skim/skim-pitch-modecfg.patch`. Keep attribution in manifest notes and source notices.

The application builder copies C/H files from a patch root into `<out>/patched` and applies `patch -p1 --forward --batch`, redirecting corresponding source inputs. That temporary directory is recreated per patch declaration: do not infer general multi-root patch composition. The builder records patch and compiled-input SHA-256 values in `build.json`, emits one mode table for runtime and trailer, and validates header, bounds and CRC-bearing metadata. See [ABI details](../architecture/loader-abi.md).
