# SKIM — first worked application port

Three credited layers are essential: **EA5JLJ** supplied SKIM and its decoder; **SQ6EMM** supplied ICAP and original IC-705 integration; **Cristiano Maranci (IZ0IEN) and the project** supplied IC-7300 packaging and platform enhancements. SKIM demonstrates the reusable platform rather than defining its scope.

Install the prebuilt SKIM executable and its configuration and dictionary using the [release quickstart](../../../INSTALL.md). The default uses VFP and eight channels.

The port uses pinned upstream `e30b97bd76c8ac150d632b672700e6f430c4514f`. Five core translation units (`cwdec.c`, `callsign.c`, `words.c`, `bigram.c`, `pskr.c`) match that source byte for byte. The application-specific adaptation in the frozen baseline changes `radio/skim.c` only through the live-pitch patch. The existing multichannel decoder, DSP, callsign processing, dictionary, formatting, logging, PCM read loop and PSKReporter logic are not project inventions.

- [Worked porting procedure](../../porting/skim-worked-example.md).
- [Port enhancements and historical distinction](port-enhancements.md).
- [Physical performance and SKDIAG](hardware-performance.md).
- [Limitations](limitations.md).

Real-time eight-channel and subsequent four-channel over-the-air decoding are HARDWARE VERIFIED — OWNER REPORTED. See the [hardware benchmark](../../validation/hardware-vfp-benchmark.md). General service compatibility and each individual UI feature are not thereby physically verified.
