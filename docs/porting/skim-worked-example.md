# Worked source port: SKIM

The pinned original is EA5JLJ SKIM `e30b97bd76c8ac150d632b672700e6f430c4514f`, originally integrated with SQ6EMM's ICAP ecosystem. The SKIM application manifest in the frozen baseline compiles `radio/skim.c` and `src/{cwdec,callsign,words,bigram,pskr}.c` with the reusable runtime. Those five core translation units match the upstream source byte for byte.

The builder stages upstream source in a temporary directory, applies **only the live pitch patch** to `radio/skim.c`, and links the app against the adapter. The patch polls decoder-only `@MODECFG` roughly once a second, accepts `pitch` in 300–900 Hz and retains configuration fallback if absent. Original station frequency calculations remain upstream logic.

The manifest declares SKIM, background operation, 16 KiB task stack, KEEP, CW/CW-R compatibility and CW activation, plus optional attribution. The builder emits ABI 6 SKIM.BIN and a CRC-bearing 64-byte metadata trailer. Put the BIN at `homebrew/SKIM.BIN`, with upstream SKIM.CFG and SKIMDICT.BIN under `homebrew/SKIM/`. Exact staging used the existing whole-build script and mtools; that script's fixed private-layout assumptions still need a portable source release.

Native registration, both launch paths, automatic compatible-mode activation, CW-family task persistence, termination outside that family, DECODE title/text/RTTY cleanup and the centered native scope are **platform capabilities**. They are not separate app-source decoder modifications. SKIM's PCM loop, multichannel DSP, callsign processing, dictionary, logging and PSKReporter logic are inherited. Network transport is unavailable.

QEMU tests cover synthetic CW (1/1), pitch (5/5), mode cycle (19/19), Homebrew decoder launch (19/19), DECODE and scope (9/9 each), plus manual transitions. Physical owner observations establish real CW decoding at a reduced single-channel configuration, 18 minutes without logged overruns. Eight channels overloaded MD4; this workflow does not claim FPU optimization solves that problem.

[Application details](../applications/skim/README.md), [performance](../applications/skim/hardware-performance.md), [historical prototype](../research/historical-development.md). This worked example remains a preview until runtime, builder and app patch sources are separately released.
