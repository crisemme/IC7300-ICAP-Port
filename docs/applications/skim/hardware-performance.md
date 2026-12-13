# SKIM physical hardware performance

In the physical comparison preceding v1.0, hardware VFP acceleration enabled real-time eight-channel CW decoding on the physical IC-7300, including over-the-air contest signals. The same default configuration moved from typically 115–140% reported processing load with software floating point to 11–13% with hardware acceleration, with zero observed audio loss in the accelerated tests.

A subsequent four-channel, 1600 Hz campaign used the same VFP executable and reported 5–6% load and longest blocks of 7–17 ms. Eight minutes of sustained operation across 80 m and 40 m had zero observed audio loss. Seven successful starts occurred within a 25-minute test session; this is not 25 minutes of uninterrupted decoding. Live contest CW decoding succeeded.

The v1.0 firmware and app were subsequently exercised on the owner’s radio at eight channels on 80 m, with 11% load, 23–25 ms longest blocks and zero observed audio loss.

See the [complete comparison, evidence and interpretation](../../validation/hardware-vfp-benchmark.md). These are owner-supplied physical hardware log results, not a universal CPU benchmark.

## Additional historical evidence and diagnostics

The initial software floating-point implementation also demonstrated useful one-channel real CW decoding, with 18 minutes without logged audio overruns. Its one-channel reported load varied from 45–51% to 8–10%; scheduler/UI preemption affects wall-time measurements. This historical result does not describe the accelerated multichannel capability.

Project SKDIAG (`f5c5caa92bb75871881db6fcffb985bda4c1bfcf`) is a separate diagnostic application: a 30-second read-loop phase followed by 90 seconds adding unmodified `cwdec.c`. It records sample delivery, read gaps, overruns, gap-fill count, processing time and decoded characters, with an arithmetic benchmark. It does not measure generation-to-native-display latency.

Historical QEMU smoke reached both phases: phase B reported 14% load, a 4 ms longest block, a 9 ms maximum read gap, zero overruns and 517 characters with the test stimulus. A physical SKDIAG run was not established. These emulator results are distinct from the physical SKIM benchmark. SKDIAG is a separate engineering diagnostic.
