# QEMU setup and instrumentation

Jeskko supplied the RZ/A1H machine, all inspected device models, MMIO map, audio stimulus and base QMP/GDB/SDK test tools. QEMU base is 11.1.1 `c3d48b7d1e89604920e5b81b91140c2ad39a1943`.

Local setup selected SDL/Ninja options and two-job builds; GUI wrapper changes made the cursor visible. These loose development files were preserved outside the loader releases. The frozen tracked QEMU delta only wires existing upstream machine sources into Kconfig/Meson. All 25 compared device source files match pinned Homebrew. No new machine, SDHI, DMAC or guest mapping is attributed to the project.

After the v1.0 freeze, BL-016 added incremental flash persistence in Homebrew emulator commit `15e16cfb812a2c4a3a148b5ce1ac58afadfeaa1a`. Its separate validation recorded 15/15 qtest checks and byte-identical tested update and rollback outputs against the legacy backend. The frozen v1.0 regression results retain their original emulator provenance. The [pinned build and fixture recipe](../../tools/emulator/README.md) describes the source pins, local inputs and replay requirements.

Original contributions are bounded diagnostic controllers and new scenarios: catalog consumers, task scheduling/load, safe stop during I/O, metadata/ABI, decoder mode policy, UI restoration, scope continuity, synthetic SKIM audio/pitch and updater/rollback fixtures. [Regression coverage](../validation/emulator-regression.md).

The emulator does not model real cache contents, SD faults, flash wear/power loss or physical decoder throughput. Its DSP/FPGA behavior is a stub. A successful model run cannot prove physical recovery. QEMU and machine source/license boundaries are detailed in [notices](../../THIRD_PARTY_NOTICES.md); no emulator binary is distributed here.
