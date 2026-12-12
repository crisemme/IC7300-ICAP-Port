# Hardware performance and SKDIAG

SK-10, December 12, after the freeze. With MD4 unmodified, the owner used EA5JLJ's existing SKIM logs to compare default eight-channel and reduced single-channel configurations.

| Configuration | Owner-reported observation |
| --- | --- |
| Eight channels, 250–2500 Hz | 102–144% reported load in overloaded intervals; longest block 49–161 ms; 1–14 audio losses/minute; fragmentary decoding |
| One channel, 300–1300 Hz | Useful real CW decoding, including calls/exchanges; 18 minutes with zero logged audio overruns |

Single-channel logs initially reported 45–51% load, later 8–10%. This load measures wall time inside decoder processing against audio time, including preemption by higher-priority stock tasks. It is not an isolated CPU instruction benchmark. UI load as an explanation for the change is INFERRED. Residual character errors remain unexplained. Zero overruns does not prove no gap interpolation or sample draining occurred.

MD4 uses soft floating point. The unchanged upstream IC-705 build uses hardware floating point. Static call-site analysis found substantial soft-float work, making it a plausible throughput contributor; scheduler/UI preemption also matters. QEMU's eight-channel 26–31% logs do not establish a universal QEMU-to-radio speed ratio. No FPU resolution is claimed here.

Project SKDIAG (`f5c5caa92bb75871881db6fcffb985bda4c1bfcf`) is a separate post-freeze window app: 30-second read-loop phase, then 90-second phase adding unmodified `cwdec.c`. It records 12/8 kHz sample delivery, read gap, overruns, gap-fill count, processing time and decoded characters, with an arithmetic benchmark. It does not edit the decoder algorithm or measure generation-to-native-display latency.

QEMU smoke reached both phases and wrote logs: phase B reported 14% load, longest block 4 ms, max read gap 9 ms, zero overruns and 517 characters with the test stimulus. A physical SKDIAG run was not established. The owner logs also exposed wrong RTC timestamps; decoding timing uses sample counts and monotonic ticks, not that calendar field.

Evidence is HARDWARE VERIFIED — OWNER REPORTED for the SKIM observations, STATIC VERIFIED for code/build inspection, QEMU VERIFIED for SKDIAG smoke. [Remaining limitations](limitations.md).
