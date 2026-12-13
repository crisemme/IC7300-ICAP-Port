# SKIM and platform limitations

Hardware-accelerated eight-channel decoding is demonstrated on physical hardware. Performance and zero observed audio loss are scoped to the [reported test configurations](../../validation/hardware-vfp-benchmark.md); long-duration and multi-radio coverage remain incomplete.

SKIM stays active across CW↔CW-R and retains its configured inversion behavior. Physical absolute frequency and pitch sweeps, exhaustive mode and refusal cases, and exhaustive TX MEM tests remain open. Tuning-bar parity is unresolved and TX MEM remains visible despite scoped refusal.

No network service or PSKReporter transport is available, and upstream PSKReporter code remains unchanged. ICAP app TX services are absent. Earlier hardware testing observed stock native TX. Physical SD fault and stress coverage remains open. Stream resets on RX-setting changes can discard samples, while acquisition gap filling may supply synthetic samples; zero overruns alone does not exclude either.

Physical rollback, external recovery, power-failure behavior, long-duration stability and multi-radio compatibility are NOT TESTED. The [updater and recovery record](../../validation/native-update-and-rollback.md) describes the tested scenarios. [Platform service matrix](../../porting/service-compatibility.md).

The running decoder has exclusive ownership of native DECODE. Restart after changing the SD card to rebuild the decoder registry.
