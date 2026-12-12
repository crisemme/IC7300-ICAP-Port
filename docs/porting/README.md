# Developer Guide — Porting IC-705 ICAP applications to the IC-7300

**Workflow preview, first hardware-validated experimental baseline.** This documentation repository cannot independently build applications. The compatibility runtime, downstream loader/SDK, source builder and regression harness are not distributed here. The steps below describe the existing engineering implementation, not currently downloadable project tooling. Publicly available upstream source alone is insufficient.

Prerequisites for a future source release: the pinned [component revisions](../validation/software-floating-point-baseline.md), licensed app source, ARM GCC/binutils (recorded GCC 14.2.1), Python 3, patch, the downstream Homebrew SDK and ABI 6 loader pinned for this baseline, upstream ICAP SDK, and QEMU with jeskko's machine plus project fixtures. SD image staging used mtools. Debian 13 was the FUJIKO host environment, not a proven platform requirement. Exact whole-workspace relocatability and bit-for-bit rebuilds remain unestablished.

## Quickstart

1. Obtain the original IC-705 application source and inspect its license, dependencies and notices. Source portability does not imply permission to redistribute every dependency.
2. Inventory service-table calls, virtual files, model checks, stack/heap needs, background behavior, RF modes and hardware dependencies.
3. Compare them with the [service compatibility matrix](service-compatibility.md). Check capability probing and unavailable hardware before editing.
4. Identify unsupported services and choose explicit fallbacks or remove the dependency. IC-705 WLAN/GPS/VHF/UHF assumptions and ICAP TX services cannot be carried across unchanged.
5. Write an [IC7300-ICAP-Port application manifest](manifest-reference.md) with sources, title, SD directory, task stack and any decoder/RF declarations.
6. Apply only required app changes. The application builder supports declared patches applied to temporary source copies; keep upstream inputs and their hashes intact.
7. Use `build_icap_app.py MANIFEST --out DIR` with `ICAP_SDK` pointing to the project Homebrew SDK. It compiles app, compatibility runtime and SDK together into a BIN.
8. Check `build.json`, input/patch/output hashes, ABI 6 and HB01 header, image bounds and trailer validation. Do not equate build success with service compatibility.
9. Stage `<NAME>.BIN` under `homebrew/` on a separate test card/image. Create the manifest's app directory and supply licensed configuration/data files there. SKIM needs upstream SKIM.CFG and SKIMDICT.BIN under `homebrew/SKIM/`.
10. Exercise startup, STOP/EXIT, restore, file I/O, audio and incompatible-mode transitions in QEMU before considering a separately planned physical test. Use the existing regression scenarios and app-specific checks. QEMU cannot establish hardware cache behavior or throughput.

## Commands supported by the engineering builder

The following assumes separately supplied pinned source trees. Variables designate user-selected locations; they are not paths shipped by this repository.

```sh
export ICAP_SDK="$H/sdk"
python3 "$C/build_icap_app.py" "$MANIFEST" --out "$OUT/hello"
```

`H` is the downstream Homebrew tree and `C` is the compatibility runtime tree. The builder accepts one positional manifest and optional `--out`; absent `--out`, output is `build-7300` beside the manifest. Relative source/include/patch-file paths resolve beside the manifest; patch roots must be absolute in the frozen application builder. Existing manifests contain engineering-specific absolute source paths and must be relocated before reuse. The whole-build script also contains fixed workspace assumptions, so no portable all-in-one command is claimed.

The existing regression runner uses `O` as its build-output root:

```sh
O="$OUT" bash "$C/tests/run_regression.sh"
```

It depends on the engineering emulator fixtures/layout. This command is a reference for that implementation, not a reproducible procedure using this repository alone. No firmware builds or new emulator/hardware tests were performed for this documentation phase.

Continue with [manifest reference](manifest-reference.md), [minimal HELLO example](minimal-application.md), and [SKIM worked example](skim-worked-example.md).
