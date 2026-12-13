# Hardware floating point for native applications

The platform supports **ARM VFPv3-D16 hardware floating-point acceleration** for computationally intensive native applications on IC-7300 firmware 1.42. SKIM demonstrates this capability with real-time eight-channel CW decoding on physical hardware. Acceleration is a platform capability that other signal-processing applications can use and extend through the native source-port workflow.

## Execution architecture

Application source is compiled and packaged with the reusable ICAP compatibility runtime. The extended Homebrew loader launches the application in the additional native RTX task slot; stock radio tasks and the UI retain their existing roles. Floating-point computation belongs to the application execution path, alongside audio adaptation and decoder processing. Native firmware service bindings, filesystem lifetime protection and MODE/DECODE integration remain reusable platform responsibilities.

The initial implementation used software floating point. The hardware-accelerated implementation uses the ARM VFPv3-D16 floating-point unit for application computation. The measured improvement is documented in the [physical benchmark](../validation/hardware-vfp-benchmark.md): the same eight-channel configuration dropped from typically 115–140% reported processing load to 11–13%, with no observed audio loss in the accelerated tests.

## Developer integration and distribution

The [manifest workflow](../porting/README.md) describes source selection, runtime integration and native packaging. Developers extending the platform must keep floating-point code generation, linked libraries, calling conventions and the loader/runtime ABI consistent. Because execution shares the native RTX environment, FPU register/state ownership and preservation across scheduling and interrupts require explicit verification; arithmetic speed alone does not establish context correctness.

The builder uses `-mfloat-abi=softfp -mfpu=vfpv3-d16` for opted-in application sources. Loader, runtime, SDK and interrupt hooks use soft float. Stock RTX enables VFP lazily for a task and saves FPSCR and d0–d15. The app stack must allow 136 bytes for the saved context. The builder rejects NEON, registers d16–d31 and VFP outside opted-in app functions.

Further validation should cover context isolation under preemption, repeated application lifecycle and error paths, additional computational workloads and sustained operation. See [RTX architecture](rtx-task-management.md), [audio bridge](audio-bridge.md) and [benchmark boundaries](../validation/hardware-vfp-benchmark.md).
