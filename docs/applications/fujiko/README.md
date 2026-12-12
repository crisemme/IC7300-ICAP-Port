# FUJIKO native demonstration

FUJIKO NATIVE ENGINE v0.1 is an independent project application built on jeskko's Homebrew ABI 4 SDK. It demonstrates a roughly two-second terminal splash followed by a 480×272 dashboard with simulated 14.025 MHz frequency, synthetic spectrum and waterfall. Its badges describe application context, not radio telemetry.

The name honors **FUJIKO**, Cristiano's Debian 13 development machine used for firmware research, reverse engineering, cross-platform development, emulation and validation. That personal historical detail does not make Debian 13 a mandatory project requirement.

The implementation uses inherited canvas, text, touch, clock and coroutine APIs; integer animation targets at most roughly 25 frames/s. The waterfall is a static 224×36 circular buffer, drawn at doubled column width, with no FFT, heap or floating point. There are no direct RF, audio, DSP or TX accesses. EXIT is accepted on release after a press begun inside its rectangle; dragging out cancels it. Closing graphics and returning restores the underlying UI through the inherited SDK mechanism.

Evidence: original `applications/fujiko_demo/{main.c,build.sh,README.md}` and native graphics demonstration build/SD checks. Independent source and build/staging are STATIC VERIFIED. Full manual SDL frame-rate, touch and restoration validation was still requested by the demo report; no physical demonstration is established. This historical ABI 4 artifact is not claimed to run unchanged under the software floating-point baseline loader's v5/v6 acceptance policy. Source is not distributed here.
