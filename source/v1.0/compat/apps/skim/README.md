# SKIM CW pitch adapter

The IC-7300 SKIM build uses EA5JLJ's pinned source and applies `skim-pitch-modecfg.patch` to a working copy. It polls the decoder-only `@MODECFG` approximately once a second. A `pitch` value from 300 to 900 Hz updates station frequency calculations. The application uses its configured pitch if the runtime supplies no valid value. The decoder translation units are unchanged.

`compat/apps/skim.json` declares the patch. The builder copies and patches the sources in the output directory and records the patch SHA-256 in `build.json`.
