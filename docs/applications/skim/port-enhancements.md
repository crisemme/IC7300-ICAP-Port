# SKIM port enhancements

| Audit ID | Initial software floating-point baseline behavior | Evidence and ownership |
| --- | --- | --- |
| SK-01 | Source package into ABI 6 SKIM.BIN with configuration/dictionary | Project packaging; EA5JLJ source and data; static, QEMU and owner-reported decoding |
| SK-02 | Homebrew picker and native MODE enter the same decoder context | Project dual-entry policy; SQ selector precedent; QEMU 19/19 |
| SK-03 | Compatible CW activation, previous-mode preference on MODE sequence where applicable | Manifest/platform policy; QEMU 19/19 per launch suite |
| SK-04 | CW↔CW-R keeps task running | Platform lifecycle; configured frequency-sign caveat remains |
| SK-05 | Leaving CW family stops task and releases DECODE | Platform supervision, not upstream pause; QEMU |
| SK-06 | Live CW PITCH via `@MODECFG`, 300–900 Hz, about one-second polling | Sole software floating-point baseline app-source patch; QEMU 5/5 |
| SK-07 | DECODE title/output, banner cleanup, conditional RTTY marker suppression, scoped TX MEM refusal, optional credit | Shared 7300 platform; native DECODE concept inherited; QEMU 9/9 and launch checks |
| SK-08 | CW-centered native spectrum, independent cursor and Icom FFT/decimation | Shared platform adaptation; QEMU spectrum 9/9 |
| SK-09 | Historical source fork with extra modifications | Superseded, not software floating-point baseline; see below |
| SK-10 | Hardware throughput characterization and SKDIAG | Separate post-freeze diagnostics; physical SKIM results, QEMU-only SKDIAG smoke |

The earlier prototype added local includes, initial channel selection, network checks/non-positive-result guard, direct pitch/sign adaptation and audio generation resets. Its automatic configured-inversion XOR live CW-R handling and application-side audio epoch reset are absent from software floating-point baseline's single pitch patch. Do not infer automatic CW-R sign correction from task continuity.

Detailed shared behavior is specified once in [MODE integration](../../architecture/native-mode-integration.md) and [DECODE integration](../../architecture/native-decode-integration.md). General physical launch is reported; both routes, absolute pitch sweep, decoder scope, refusal and transition cases individually remain without dedicated physical evidence.
