# IC7300-ICAP-Port v1.0 source

This package contains the downstream Homebrew loader and SDK, firmware container tooling, ICAP compatibility runtime, manifest builder and example manifests, the ICAP SDK header and HELLO example, and the pinned EA5JLJ SKIM sources and data. The SKIM manifest applies one patch for live CW pitch and mode configuration.

> [!IMPORTANT]
> **Regional firmware compatibility**
>
> IC7300-ICAP-Port v1.0 has been developed and tested exclusively on the European (EU) version of the Icom IC-7300 running original Icom firmware 1.42.
>
> Japanese (JA) and other regional variants may use different firmware or hardware configurations and have not been validated.
>
> Passing SHA-256 verification confirms the identity and integrity of the firmware file, not compatibility with the physical radio's regional variant.
>
> Do not install this firmware on unvalidated regional variants.

## Build on Linux

The reference toolchain is Python 3.13.5, Arm GNU GCC 14.2.1 (Debian `15:14.2.rel1-1`), binutils 2.44 (Debian `2.44-3+23+b1`) and GNU patch. Put `arm-none-eabi-gcc`, `arm-none-eabi-nm`, `arm-none-eabi-objcopy` and `arm-none-eabi-objdump` on PATH. The compiler must supply its matching `libgcc`.

From the extracted source directory, run the commands below. Supply [Icom's original IC-7300 1.42 file](https://www.icomjapan.com/support/firmware_driver/4102/) with SHA-256 `8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32`. Use a new work directory for each build.

```sh
python3 homebrew/sdk/loader/build.py /path/to/7300_142.dat build/7300_999.dat
python3 compat/build_icap_app.py compat/apps/skim.json --out build/skim
python3 compat/build_icap_app.py compat/apps/hello.json --out build/hello
sha256sum build/7300_999.dat build/skim/SKIM.BIN build/hello/HELLO.BIN
```

Compare the resulting hashes with `RELEASE_MANIFEST.json`. The loader's intermediate build is written under `homebrew/sdk/loader/build`. The end-user generator is the supported installation path.

## Extend the platform

Use `compat/apps/hello.json` as a starting point and `compat/apps/skim.json` for native decoder integration. The builder embeds app options and CRC-bearing Homebrew metadata, and writes input, patch and artifact hashes in `build.json`. Paths in manifests are relative to the manifest. ABI 6 apps use `app_icap.ld` and the Homebrew runtime.

Opt in with `"fpu": "vfpv3-d16"`. The builder uses softfp for app translation units and keeps the runtime and loader soft-float. Keep VFP out of interrupt callbacks and budget 136 bytes of FPU context per switched-out app task. The [porting guide](https://github.com/crisemme/IC7300-ICAP-Port/blob/main/docs/porting/README.md) documents the service and manifest interfaces.

See the component licenses under `homebrew`, `compat` and `skim`. Linked compiler helper code comes from GCC's `libgcc` under the [GCC Runtime Library Exception](https://www.gnu.org/licenses/gcc-exception-3.1.html). Attribution goes to jeskko, SQ6EMM, EA5JLJ and IZ0IEN.
