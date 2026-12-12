# Finding 002 — Comparative PCM producer analysis

Classification: Research result; IC-02/04, SK-10.

## Scope

IC-705 ICAP versus IC-7300 software floating-point baseline RX delivery.

## Original behavior

Icom supplies PCM and SQ6EMM exposes 8 kHz ICAP on the IC-705; jeskko supplies the 48→12 kHz Homebrew acquisition path.

## Project observation

The 7300 bridge adds stateful 12→8 kHz FIR in app context. Stock native scope uses a different 48 kHz queue cursor. Hardware load therefore cannot be inferred from similar producer functions alone.

## Technical evidence

Service-root/shared-state/producer cross-references and pinned audio source distinguish ISR producer, app resampler and decoder. See [audio bridge](../architecture/audio-bridge.md).

## Implemented correction, if any

No stock PCM producer replacement. The implemented bridge adapts the contract.

## Validation status

STATIC VERIFIED selected producer relationships; QEMU VERIFIED synthetic CW; real one-channel decoding HARDWARE VERIFIED — OWNER REPORTED.

## Remaining limitations

Physical rate/gap capture incomplete; matching producers does not establish ABI equivalence.

## Upstream attribution

Icom PCM/native DSP, jeskko acquisition and SQ6EMM ICAP precede this adaptation.
