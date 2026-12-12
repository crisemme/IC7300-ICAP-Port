# RTX scheduler extension and lifecycle

IC-07 / AM-10. Original Homebrew enters apps on the UI thread and cooperatively yields. The project adapts **Icom's existing RTX scheduler** to run native background applications; it does not implement a new scheduler. SQ6EMM's task-oriented ICAP architecture informed this work.

An initial stock task-create experiment failed to return through SVC. Historical calls used even pointers for Thumb routines. Runtime commit `b1c2a12` corrected create `0x20188175`, free-slot `0x2018763d`, delay `0x20186d0d`, terminate `0x201870fd`. This exposed a second independent obstacle: all **11 task slots** were occupied.

Loader commit `a95a80868606c9feab781df5be55006f0dd3d8fa` extends capacity **11→12**, relocates active task-control and pool arrays into loader memory and redirects 13 kernel literals plus two configuration values. Runtime follows the relocated kernel literal at `0x20188344` instead of assuming the old table address. Frozen table/pool addresses are `0x20602808` / `0x20602588`; source-derived symbols, not those artifact addresses, govern new builds.

The app executes at raw priority 1, below stock tasks (minimum 2). The native UI continues supervising it. A separate painted, aligned stack is allocated from the SDK heap, with accepted task size 4096–0xfff8 bytes after alignment; SKIM requests 16 KiB, separate from the 8 KiB bootstrap stack.

Lifecycle states are IDLE, STARTING, RUNNING, STOPPING, EXITED or KILLED, RELEASED, then IDLE after remaining cleanup. STOP is cooperative first. If ignored for 3000 ms, the supervisor requests forced termination, bounded by the outstanding-I/O gate. Native spectrum ownership is active only in RUNNING. TCB and task stack are released; file handles, audio, heap and UI are closed/restored afterward. A failed create returns allocated storage and state cleanly.

STATIC VERIFIED through frozen loader literals/ELF and runtime task code. QEMU initial RTX **37/38**, isolated rerun **38/38**. Physical boot and SKIM task execution are owner reported; exhaustive lifecycle and fault stress are NOT TESTED. A hung SD request can deliberately prevent teardown to preserve memory lifetime. [I/O lifetime](filesystem-io-lifecycle.md), [regression record](../validation/emulator-regression.md).
