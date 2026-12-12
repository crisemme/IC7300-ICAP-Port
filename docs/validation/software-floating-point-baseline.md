# Initial software floating-point baseline

Historical artifact identifier: `icap-beta1-md4`, frozen December 12, 2026 at 11:36; build recorded at 10:33. This is the **initial software floating-point implementation**, not a public release version.

These pinned identities support reproducibility of the initial implementation and its verification. They do not identify the later hardware-accelerated software. See the [physical VFP benchmark](hardware-vfp-benchmark.md) for current performance evidence.

| Input/component | Pinned identity |
| --- | --- |
| IC-7300 base | 1.42; DAT SHA-256 `8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32` |
| Jeskko Homebrew foundation | `84fb65b457f00bddcf5fb3d044e9f29dad3be48b` |
| software floating-point baseline loader/SDK | `db4a4df31e6227f33e126334b20405fc6fe04634` |
| software floating-point baseline compatibility runtime | `be99496a07555744722bbfa554a2a2fb63ca51f1` |
| SQ6EMM ICAP SDK | `a955722109900952f11ebec508f15b1052498057` |
| EA5JLJ SKIM | `e30b97bd76c8ac150d632b672700e6f430c4514f` |
| SQ6EMM firmware research reference | `1c954fca97da861c015561cf878a70a260610f60`, IC-705 1.41E v17 |
| QEMU | 11.1.1 base `c3d48b7d1e89604920e5b81b91140c2ad39a1943` plus inherited machine integration |

Candidate historical filename `hb_loader_142_v5.dat` contains an **ABI 6** loader despite the v5 suffix. Size **3,954,089 bytes**, SHA-256 **`ba68895b619ff3fe7591a35bb49bd30dffeb0db26516fe9e9be8ac9bf0c813df`**. SKIM.BIN SHA-256 `4907468e856b033de05d24348e566755338d0f0e05ffe6ecce7c1229ac3ed05d`. Neither artifact is distributed here.

The freeze preserved source, build inputs/outputs, loader ELF, scripts and regression records. Its 630 manifest entries matched in the provenance audit. Tagged source corresponds to the compiled state apart from a subsequent test-only launch-suite edit. A rebuild was not performed, so bit-reproducible rebuilding is unestablished.

The frozen verifier checks original instructions, allowed body windows, appended ELF payload, symbol-derived branches and relocated RTX structures; the recorded audit rerun passed. It checked 11 branch sites, three native command pointers, 13 RTX literals and two configuration fields. The 10,296-byte appended loader matched the saved blob. The original body span contains **136 differing bytes**, separate from inserted padding/loader and container changes. This number is not the total DAT byte difference. [Verification methodology](../tooling/firmware-verification.md).

The freeze originally recorded hardware untested. Later [owner-reported physical observations](001-first-physical-hardware-validation.md) add installation/operation evidence without rewriting that historical state or validating every feature. Initial regression was 120/121; isolated RTX rerun 38/38. [Detailed suites](emulator-regression.md).
