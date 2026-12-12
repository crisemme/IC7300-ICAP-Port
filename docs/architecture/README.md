# Reusable platform architecture

The runtime implements SQ6EMM ICAP contracts on Icom IC-7300 1.42 using jeskko Homebrew transport. Original project extensions are model bindings, packaging, task relocation, lifecycle protection and native decoder policy.

- [Platform overview](platform-overview.md): components and execution contexts.
- [Services](service-adaptation.md) and [audio bridge](audio-bridge.md).
- [Loader ABI, packaging and decoder registry](loader-abi.md).
- [RTX task management](rtx-task-management.md).
- [Filesystem I/O lifetime](filesystem-io-lifecycle.md).
- [Native MODE integration](native-mode-integration.md).
- [Native DECODE and spectrum](native-decode-integration.md).
- [Developer workflow and manifest](../porting/README.md).

These documents describe the first hardware-validated experimental baseline (internal identifier `icap-beta1-md4`, abbreviated MD4 in historical records). The compatibility runtime, downstream loader/SDK and application builder sources are not distributed in this repository. Later diagnostic work is explicitly identified separately.
