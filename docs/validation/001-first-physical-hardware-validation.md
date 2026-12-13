# Validation 001 — First Physical Hardware Milestone

- Date: 2026-12-12
- Developer and operator: Cristiano Maranci, IZ0IEN
- Hardware: Icom IC-7300
- Base firmware: 1.42
- Implementation: initial software floating-point baseline
- Evidence: HARDWARE VERIFIED — OWNER REPORTED (scoped observations below)

## Overview

The software floating-point baseline experimental firmware was successfully installed
on a physical IC-7300 using the native Icom SD card
firmware update procedure.

The radio successfully booted and remains operational
on the developer's own transceiver.

This milestone establishes that the current ICAP porting
architecture can operate beyond the emulated environment.

## Firmware identity

- Loader commit:
  db4a4df31e6227f33e126334b20405fc6fe04634
- Runtime commit:
  be99496a07555744722bbfa554a2a2fb63ca51f1
- SDK commit:
  a955722109900952f11ebec508f15b1052498057
- Candidate size: 3954089 bytes
- Candidate SHA-256:
  ba68895b619ff3fe7591a35bb49bd30dffeb0db26516fe9e9be8ac9bf0c813df

The firmware image is not distributed with this report.

## Physical hardware observations

| Function | Result |
|---|---|
| Native firmware installation | PASS |
| Initial boot | PASS |
| Cold restart | PASS |
| Native user interface | PASS |
| RX and audio | PASS |
| TX operation | PASS |
| Spectrum and waterfall | PASS |
| Operating modes and filters | PASS |
| Homebrew menu | PASS |
| Firmware Update menu accessibility | PASS |
| SKIM application launch | PASS |
| Real over-the-air CW decoding | PASS |

## SKIM performance

Initial testing with the eight-channel decoder
configuration revealed processing throughput limitations
and audio overruns.

A reduced single-channel configuration restored useful
real-world CW decoding.

The reduced configuration operated for 18 minutes
without logged audio overruns.

These are historical software floating-point observations. Subsequent
[hardware VFP tests](hardware-vfp-benchmark.md) demonstrate real-time
eight-channel decoding with no observed audio loss in those tests.

## Previous emulation validation

During MD4 development, one PCM-writer sampling check failed because two
consecutive observations returned the same value. Sampling aliasing was
suspected but could not be established conclusively. An isolated rerun passed
all 38 RTX checks.

The final v1.0 implementation also passed all 38 RTX checks, including the
same PCM-writer probe. The historical observation is retained for research
transparency and is not classified as an outstanding v1.0 issue.

## Outstanding validation

The following are not established by this milestone:

- Physical firmware rollback.
- External hardware recovery.
- Exhaustive TX interlock and transition testing.
- Long-term operational stability.
- Compatibility across multiple physical transceivers.
- General compatibility with third-party ICAP applications.

## Conclusion

The software floating-point baseline represents the first successful physical
hardware milestone of IC7300-ICAP-Port.

Native radio operation, including reception and transmission,
has been demonstrated alongside real-world CW decoding
through the ported SKIM application.

SKIM validates the initial application integration
architecture but does not define the full scope of the
ICAP porting platform.

This remains an experimental development milestone,
not a production firmware release.
