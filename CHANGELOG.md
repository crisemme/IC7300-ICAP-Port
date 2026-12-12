# Changelog

## Native applications and hardware acceleration — 2026-12-12

- Present the independent firmware engineering platform, native background execution, reusable runtime and developer workflow.
- Document ARM VFPv3-D16 acceleration and owner-supplied physical results: eight-channel SKIM load falls from typically 115–140% to 11–13%, with real-time contest CW decoding and no observed audio loss in the accelerated tests.
- Add the subsequent four-channel campaign: 5–6% load, 7–17 ms longest blocks and eight minutes without observed audio loss across 80 m and 40 m; seven starts within a 25-minute session.
- Add architecture and benchmark references; distinguish published documentation/catalog patch from software awaiting public distribution.
- Replace internal milestone narrative and obsolete limitations with descriptive implementation names while retaining useful historical artifact and numerical evidence.

## Earlier engineering documented

- 2026-12-12: initial software floating-point artifact preserved; initial emulator checks 120/121 and isolated RTX checks 38/38; owner-reported physical installation and CW decoding.
- 2026-12-11: native windows and ABI 5, followed by task relocation, ABI 6 and native decoder lifecycle.
- 2026-12-10: firmware map/loader analysis and independent catalog flags correction.

Dates describe engineering evidence and documentation, not public software release dates. This update performs no firmware build or new emulator/hardware test.
