# Native MODE integration

IC-10 / SK-02–05. SQ6EMM already selected registered ICAP decoders through a native RTTY/EXTRA selector. The project adapts the mechanism to IC-7300 command tables and adds manifest-driven RF policy and decoder-aware Homebrew launch.

Only the intended MODE RTTY button is intercepted; other contexts fall through to stock handling. The decoder registry drives both that selector and Homebrew Apps. Both routes start registered SKIM in the same decoder context and open native DECODE. MODE cycling can prefer the previous compatible RF mode. The Homebrew picker uses the manifest's configured activation without that sequence history.

`rf_compat` declares allowed native modes and `rf_activate` the fallback activation. The loader requests a stock transition, reads state back and refuses a launch if the requested compatible state is not reached. While running, supervision deselects an incompatible decoder automatically, retires its task and releases DECODE ownership. Stock behavior is preserved outside owned contexts.

For SKIM, CW and CW-R are compatible and CW is the activation target. CW↔CW-R keeps the task alive; leaving that family terminates it, rather than merely pausing EA5JLJ's internal read loop. Persistence does not prove automatic CW-R frequency-sign adjustment.

STATIC VERIFIED in `hb_rtty_key`, `decoder_from_picker`, `decoder_supervise`, `rf_target/rf_set`; QEMU VERIFIED mode cycle **19/19**, Homebrew decoder launch **19/19**, plus recorded manual transitions. General launch is owner reported physically; both launch paths and each refusal/transition case individually lack physical records. [SKIM enhancements](../applications/skim/port-enhancements.md).
