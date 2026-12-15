# Troubleshooting and reference

> [!IMPORTANT]
> **Regional firmware compatibility**
>
> IC7300-ICAP-Port v1.0 has been developed and tested exclusively on the European (EU) version of the Icom IC-7300 running original Icom firmware 1.42.
>
> Japanese (JA) and other regional variants may use different firmware or hardware configurations and have not been validated.
>
> Passing SHA-256 verification confirms the identity and integrity of the firmware file, not compatibility with the physical radio's regional variant.
>
> Do not install this firmware on unvalidated regional variants.

## 11 Troubleshooting

| Symptom | Possible cause | Corrective action |
| --- | --- | --- |
| The computer has no Python installation. | Python is required. | Install Python 3.10 or later from [Python downloads](https://www.python.org/downloads/) or your Linux package manager. |
| `py -3` or `python3` is not available. | The Python command is missing from the command path. | Check the Python installation and the command path. Open a new PowerShell or terminal window. Repeat the version check. |
| The generator cannot find `7300_142.dat`. | The file is in another folder or is still in the Icom ZIP file. | Extract `7300_142.dat` into the project folder. Run the command from that folder. |
| The original firmware checksum differs. | The file is incorrect or damaged. | Stop. Download Icom firmware 1.42 again. Check the checksum of the extracted DAT. |
| `7300_999.dat` already exists. | A previous run created the file. | Move the existing output file to another folder. Run the generator again. |
| Firmware generation fails. | An input or project file is missing, or the project folder does not permit writes. | Stop. Read the error message. Extract the project archive to a writable folder. Check the input checksum before you try again. |
| The generated firmware checksum differs. | The output is incorrect or damaged. | Do not install the file. Verify the input and project files. Generate a new output file. |
| **Homebrew Apps** is missing. | The modified firmware may not be active. | Scroll through **SD Card**. If **Homebrew Apps** is still missing, stop. Record the update result and see Section 12. |
| **SKIM** is missing from **Homebrew Apps**. | The card layout is incorrect, or the radio did not read the new application list. | Turn off the radio. Check `homebrew/SKIM.BIN` on the card. Restart the radio with the card installed. |
| SKIM does not start. | The radio is transmitting or cannot select a compatible mode. | Return to receive. Select **CW**. Start SKIM from **Homebrew Apps**. If it still fails, verify the three SKIM file locations. |
| The configuration or dictionary file is missing. | The `SKIM` folder is incomplete. | With the radio off, restore `SKIM.CFG` and `SKIMDICT.BIN` to `homebrew/SKIM`. Restart the radio. |
| SKIM runs but text stops updating. | **HOLD** is active, or no usable signal is present. | If **HOLD** is active, touch **HOLD**. Tune to a clear CW signal. |
| SKIM displays unwanted characters. | One or more channels contain mostly noise. | Tune to a clear CW signal. If necessary, reduce `chans` or narrow the tone search range as described in Section 10. |

## 12 Recovery limitations

The author verified installation and SKIM operation on one radio. The project verified a return to original firmware in an emulator. Physical rollback and external recovery remain unverified.

**CAUTION — If the update is still in progress, keep the radio on.** Keep the SD card in the radio. Follow the [Icom update precautions](https://www.icomjapan.com/support/firmware_driver/4102/).

If the radio cannot start, stop further update attempts. Record the last indication on the display. This manual has no verified emergency recovery procedure.

## Appendix A — File checksums

Compare file checksums with the values below. If an update file checksum differs, do not install that file.

Use `SHA256SUMS` from the archive to check all extracted files. Use the release checksum list to check each ZIP and the separate PDF asset.

| File | SHA-256 |
| --- | --- |
| `7300_142.dat` | `8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32` |
| `7300_999.dat` | `5ea3e60a571fde4a8f0c7be3780411cd411b9433481011935f1ad1183ea10314` |
| `generate.py` | `8814d592ac82fa8e8f2898edb9da98a1d0a224a0888a1fbd33b9284252d5f874` |
| `loader.bin` | `7453d5b2055ceb29e5b9409fcffb8d08ef698880aaea740baedc5f66b2d3dd7f` |
| `SKIM.BIN` | `d958598591e08ae3363098795cf8fcbe19f403d2be0381e1fc7cd0d72f3ccb50` |
| `SKIM.CFG` | `e8ce553137afb340bcda046cbb594a3c71493b70cced77490130b4d0ded2765a` |
| `SKIMDICT.BIN` | `f8c4b72bcf0fd47a607b9e929c8b38049578cf24cbb3ac00618e40694478ccf7` |
