# Filesystem I/O lifetime protection

IC-08. This is an original robustness contribution to the reusable runtime. It addresses ownership of storage during queued **Icom SD RPC**, independently of the [DMA app-loading observation](../findings/005-sd-dma-loading.md).

Forced-stop experiments showed delayed CPU/DMA writes after terminating the original requesting task. A posted request retained path, buffer, result-pointer and scratch storage, including addresses on the app stack. Terminating the task and reusing that storage before the SD dispatcher completes can corrupt later allocations.

The correction uses an atomic ACTIVE/KILL gate in `src/task.c:icc_rpc_begin/icc_rpc_end`. Begin acquires ACTIVE before posting, or parks if termination has already been decided. The supervisor atomically sets KILL, preventing subsequent requests. If ACTIVE was set, teardown waits; `src/files.c:wait_request` clears ACTIVE only after stock completion. Only then can forced termination release task storage. The UI thread can perform final cleanup after the app task retires.

This closes the decision-to-post race as well as the obvious wait window. Simply checking an outstanding count after posting would leave a race. Returning from a wait with still-live storage is the lifetime boundary.

STATIC VERIFIED in runtime commits `6bfcda5`, `2de9e28`; QEMU VERIFIED in `tests/test_kill_io.py`, **9/9** after correction using XKIO. Hung requests deliberately retain memory and can report a stuck I/O error instead of reclaiming live storage. Cancellation of permanently hung stock I/O and physical fault stress remain NOT TESTED. See [Finding 007](../findings/007-task-teardown-sd-rpc.md).
