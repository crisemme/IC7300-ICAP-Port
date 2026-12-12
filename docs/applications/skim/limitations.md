# SKIM and platform limitations

Hardware-accelerated eight-channel decoding is demonstrated on physical hardware. Performance and zero observed audio loss are scoped to the [reported test configurations](../../validation/hardware-vfp-benchmark.md); long-duration and multi-radio coverage remain incomplete.

CW-R task continuity does not establish automatic offset-sign adaptation; the automatic prototype change is not in software floating-point baseline. Physical absolute frequency/pitch sweeps, both launch routes separately, each mode/refusal case and exhaustive TX MEM tests remain NOT TESTED. Tuning-bar parity is unresolved and TX MEM remains visible despite scoped refusal.

No network service or PSKReporter transport is available, although upstream PSKReporter code remains unchanged. ICAP app TX services are absent; stock native TX was observed. Occasional runtime `ICAP_E_IO` has an unresolved source. Stream resets on RX-setting changes can discard samples, while acquisition gap filling may supply synthetic samples; zero overruns alone does not exclude either.

Physical rollback, external recovery, power-failure behavior, long-duration stability and multi-radio compatibility are NOT TESTED. The historical [NO-GO and recovery concerns](../../validation/native-update-and-rollback.md) are preserved in context. [Platform service matrix](../../porting/service-compatibility.md).
