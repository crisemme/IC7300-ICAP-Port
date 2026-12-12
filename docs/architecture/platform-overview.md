# Platform overview

IC-01–13 describe reusable contributions. The original source application is compiled with the ICAP SDK header, the IC-7300 adapter and Homebrew runtime. The builder emits an HB01 BIN and metadata, not an IC-705 APP binary. The loader owns discovery, native launch policy and the added scheduler slot; the compatibility runtime owns app resources and service bindings.

```text
ICAP source (upstream) + manifest (project)
                 |
      source builder (project)
                 |
       HB01 BIN + metadata
                 |
Homebrew loader (jeskko + project extensions)
     | UI supervisor       | stock RTX app task
     | window / DECODE     | ICAP application and service adapter
     +---------------------+
             Icom native firmware services
```

UI operations run on the native UI thread. The app runs in the added low-priority RTX slot. RX acquisition runs in the inherited ISR hook; 12-to-8 kHz conversion runs in app context. Stock SD dispatch retains pointers until completion, requiring an explicit lifetime gate before forced task teardown.

Hardware VFPv3-D16 acceleration supports application computation; see [floating-point architecture](hardware-floating-point.md) and [physical results](../validation/hardware-vfp-benchmark.md).

The native service map is specific to firmware 1.42. Function matching can help find another model's service but does not validate its ABI, shared state or ownership rules. See [matching](../tooling/firmware-semantic-matching.md) and [compatibility](../porting/service-compatibility.md).
