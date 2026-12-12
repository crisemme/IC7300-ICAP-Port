# SKIM and platform limitations

Frozen MD4's default eight-channel workload exceeds useful real-time capacity on the observed radio. A single-channel profile demonstrates decoding but is not a general performance solution. Active FPU development is excluded and pending separate validation.

CW-R task continuity does not establish automatic offset-sign adaptation; the automatic prototype change is not in MD4. Physical absolute frequency/pitch sweeps, both launch routes separately, each mode/refusal case and exhaustive TX MEM tests remain NOT TESTED. Tuning-bar parity is unresolved and TX MEM remains visible despite scoped refusal.

No network service or PSKReporter transport is available, although upstream PSKReporter code remains unchanged. ICAP app TX services are absent; stock native TX was observed. RTC conversion produces wrong dates on hardware. Occasional runtime `ICAP_E_IO` has an unresolved source. Stream resets on RX-setting changes can discard samples, while acquisition gap filling may supply synthetic samples; zero overruns alone does not exclude either.

Physical rollback, external recovery, power-failure behavior, long-duration stability and multi-radio compatibility are NOT TESTED. The historical [NO-GO and recovery concerns](../../validation/native-update-and-rollback.md) are preserved in context. [Platform service matrix](../../porting/service-compatibility.md).
