# Developer Guide — Porting IC-705 ICAP applications to the IC-7300

Browse the [v1.0 source tree](../../source/v1.0/SOURCE_TREE.md) or download the [v1.0 developer source archive](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0-source-EU-docs.zip) and build [HELLO](#build-from-the-developer-archive) first. It contains the ABI 6 loader, Homebrew SDK, compatibility runtime, manifest builder and pinned ICAP header. Install Arm GNU GCC/binutils, Python 3 and GNU patch. The reference build uses GCC 14.2.1 and binutils 2.44.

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
10. Exercise startup, STOP/EXIT, restore, file I/O, audio and incompatible-mode transitions in QEMU before considering a separately planned physical test. Plan app-specific checks using the [recorded regression scenarios](../validation/emulator-regression.md). The [project harness](../../tools/emulator/README.md) documents how to run those scenarios with local inputs. QEMU cannot establish hardware cache behavior or throughput.

## Build from the developer archive

Run these commands from the extracted archive or from `source/v1.0` in the Git checkout.

```sh
python3 compat/build_icap_app.py compat/apps/hello.json --out build/hello
python3 compat/build_icap_app.py compat/apps/skim.json --out build/skim
```

The builder uses the packaged Homebrew SDK by default. Relative source, include and patch paths resolve beside the manifest. Set `ICAP_SDK` to select an alternate SDK for development. For QEMU validation, see the [emulator setup and tooling status](../tooling/qemu-test-infrastructure.md).

Continue with [manifest reference](manifest-reference.md), [minimal HELLO example](minimal-application.md), and [SKIM worked example](skim-worked-example.md).
