# Minimal application: upstream HELLO

SQ6EMM's SDK `examples/hello/hello.c` at `a955722109900952f11ebec508f15b1052498057` is the validated minimal source example. The application builder uses the baseline's HELLO manifest to compile it unchanged with a 4096-byte task stack. Its actual sequence is:

1. Enter `app_main(const struct icap_svc *svc)` and call `icap_use(svc)` first.
2. Call `icap_clear()` and `icap_print("Hello from ICAP!")`.
3. Set a model label with `icap_set_line`.
4. Loop on `!icap_should_stop()`, read `icap_clock_now`, update a clock line, and `icap_sleep_ms(200)`.
5. Return zero after stop.

Use the licensed upstream file with the [HELLO manifest](manifest-reference.md) and [builder invocation](README.md). This guide describes existing validated code rather than introducing a new untested example implementation.

Two limitations make HELLO instructive: its IC-705-versus-IC-9700 ternary labels `radio_id=0x7300` as IC-9700, so a real port should adapt the cosmetic model test; and clock display does not prove correct hardware RTC conversion. MD4's observed physical timestamps are wrong. Native window live-redraw parity also remains limited.

For broader diagnostics, TICK exercises sleep/task identity, WORK scheduling load, XDEC decoder metadata/output, XFIO filesystem operations and XKIO stop during outstanding I/O. These are engineering fixtures, not a claim that arbitrary SDK apps already work. Their sources and the builder await a separate source release.
