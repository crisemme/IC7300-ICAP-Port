# Audio bridge

IC-04 / SK-08. Icom supplies the stock PCM producer. Jeskko's inherited Homebrew ISR path taps 48 kHz RX blocks and decimates to a 12 kHz ring. SQ6EMM defines ICAP's 8 kHz audio service contract. The project's reusable bridge adds stateful **12-to-8 kHz 3:2 polyphase FIR resampling**, using a 193-tap filter and 64-bit accumulation in the app task. SKIM's decoder and PCM read loop remain EA5JLJ's work.

The 16,384-sample 12 kHz ring represents about 1.37 seconds. Overrun drains the queue, resets FIR history and reports `ICAP_E_OVERRUN`. RX settings changes also drain/reset the stream. The inherited acquisition path detects missing block timing and inserts interpolated samples; gap counts distinguish this from ring overruns. Pitch/filter/mode resets can drain samples without counting them as overruns. The runtime suppresses tapped RX audio while TX is observed; exhaustive TX transitions are NOT TESTED.

The native DECODE scope has a separate cursor over the stock 48 kHz queue and reuses Icom decimation/FFT. It is not SKIM's 8 kHz input. Thus a scope-ring sampling ambiguity does not establish a decoder PCM drop.

STATIC VERIFIED in `audio/{resample.c,resample_coeffs.h}`, `src/audio.c`, stock state readers and Homebrew audio runtime. QEMU VERIFIED through resampler/adapter checks and synthetic CW; real decoding is HARDWARE VERIFIED — OWNER REPORTED at one channel. Physical sample-rate and gap characterization remain incomplete. See [Finding 002](../findings/002-pcm-producer-comparison.md) and [hardware throughput](../applications/skim/hardware-performance.md).
