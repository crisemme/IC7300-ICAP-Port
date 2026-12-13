# Physical hardware VFP benchmark

## Release build

The owner reported running the prepared v1.0 DAT and SKIM package at eight channels on 80 m. The recorded session reported 11% load, 23–25 ms longest blocks and zero observed audio loss. The reported UI checks covered normal RTTY return, restoration of the stock DECODE buffer, the SKIM title and repeated picker launches.

## Earlier eight-channel comparison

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

## Initial one-channel software run

The first software-floating-point implementation decoded live CW on one channel for 18 minutes without logged audio overruns. Reported load varied from 45–51% down to 8–10%. Scheduler and UI preemption affect those wall-time observations. See the [first physical hardware milestone](001-first-physical-hardware-validation.md).

## Interpretation and evidence boundaries

The owner supplied the physical observations. Both campaigns below the release-build section used firmware DAT SHA-256 `ba68895b619ff3fe7591a35bb49bd30dffeb0db26516fe9e9be8ac9bf0c813df`. The eight-channel comparison used the software SKIM SHA-256 `4907468e856b033de05d24348e566755338d0f0e05ffe6ecce7c1229ac3ed05d` and VFP SKIM SHA-256 `b74c53aab1c85e660ca5fcb08f954fe8064f17e97644f79f8d207a273168bb8b`. The four-channel session used that same VFP executable with a different configuration. The release executable contains the same six SKIM application objects and different runtime objects and metadata.

SKIM's reported processing load measures decoder processing wall time against audio duration, including preemption by higher-priority firmware tasks. The approximately tenfold improvement and approximately 90% reduction describe this workload, not universal CPU throughput. The 11–13% load leaves substantial processing headroom in the observed configuration, without guaranteeing capacity for arbitrary additional workloads.

Zero observed audio loss is scoped to these tests. It does not establish that all acquisition gaps, interpolation, stream resets or long-duration faults are absent. Decoder character accuracy was not quantified by a controlled error-rate test. Scheduler/FPU context stress, multi-radio reproducibility and long-duration validation remain further work.

The [initial software artifact record](software-floating-point-baseline.md) retains exact historical identities; it does not identify the accelerated implementation. See [floating-point architecture](../architecture/hardware-floating-point.md) and [SKIM hardware notes](../applications/skim/hardware-performance.md).
