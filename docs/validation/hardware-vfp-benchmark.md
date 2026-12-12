# Physical hardware VFP benchmark

## Eight-channel comparison

The owner, Cristiano Maranci (IZ0IEN), supplied results directly from physical IC-7300 test logs using the same default eight-channel SKIM configuration. These observations compare the initial software floating-point implementation with the hardware-accelerated implementation, not emulator timings.

| Metric | Software floating-point | Hardware VFP acceleration |
|---|---:|---:|
| Simultaneous CW channels | 8 | 8 |
| Typical processing load | 115–140% | 11–13% |
| Observed processing load range | 79–144% | 11–13% |
| Longest processing block | 49–161 ms | 25–42 ms |
| Audio loss | Up to 14 events/min | Zero observed |

This is an **approximately 10-fold reduction in reported processing load**, or **approximately 90% less processing demand** for this workload. Hardware acceleration enabled successful **real-time eight-channel CW decoding**, including real over-the-air contest signals, with **no observed audio loss** and substantial remaining processing headroom.

## Subsequent four-channel campaign

| Metric | Owner-reported physical result |
| --- | --- |
| Simultaneous CW channels | 4 |
| Bandwidth | 1600 Hz |
| Processing load | 5–6% |
| Longest processing blocks | 7–17 ms |
| Sustained operation | Eight minutes across 80 m and 40 m |
| Audio loss during sustained operation | Zero observed |
| Successful application starts | Seven within a 25-minute test session |
| Live signal result | Successful contest CW decoding |

The 25-minute session includes application starts and is not evidence of 25 minutes of uninterrupted decoding.

## Interpretation and evidence boundaries

**HARDWARE VERIFIED — OWNER REPORTED:** the measurements and successful real over-the-air decoding are supplied by the owner from his radio logs. No new hardware run or independent reproduction was performed for this documentation update. The original logs and accelerated artifact identities are not published here; no accelerated build hash or new regression result is asserted.

SKIM's reported processing load measures decoder processing wall time against audio duration, including preemption by higher-priority firmware tasks. The approximately tenfold improvement and approximately 90% reduction describe this workload, not universal CPU throughput. The 11–13% load leaves substantial processing headroom in the observed configuration, without guaranteeing capacity for arbitrary additional workloads.

Zero observed audio loss is scoped to these tests. It does not establish that all acquisition gaps, interpolation, stream resets or long-duration faults are absent. Decoder character accuracy was not quantified by a controlled error-rate test. Scheduler/FPU context stress, multi-radio reproducibility and long-duration validation remain further work.

The [initial software artifact record](software-floating-point-baseline.md) retains exact historical identities; it does not identify the accelerated implementation. See [floating-point architecture](../architecture/hardware-floating-point.md) and [SKIM hardware notes](../applications/skim/hardware-performance.md).
