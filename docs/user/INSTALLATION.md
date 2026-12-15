# Installation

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

## 02 Supported equipment

Validated compatibility is limited to the **European (EU) Icom IC-7300** running original Icom firmware **1.42**. The input file is `7300_142.dat`.

**CAUTION — Install the modified firmware only on the IC-7300.** The **IC-7300MK2** is a different model. Other models are outside the supported range.

### 02.1 Check the radio model and version

1. Check that the model on the radio is **IC-7300** and confirm that it is the **European (EU)** version. If the regional variant is unknown or unvalidated, stop.
2. Open **MENU › SET › Others › Information**.
3. Touch **Version**.
4. Check that **Main CPU** shows **1.42**.

If the model, regional variant or version differs, stop. For a radio with unknown or modified firmware, stop. See the [Icom IC-7300 Full Manual](https://www.icomjapan.com/support/manual/2271/).

## 03 Required software and files

| Item | Requirement |
| --- | --- |
| Computer | Use Windows with PowerShell or Linux with a terminal. |
| Python | Use Python 3.10 or later with its standard library. |
| Project archive | Download [IC7300-ICAP-Port-v1.0-EU-docs.zip](https://github.com/crisemme/IC7300-ICAP-Port/releases/download/v1.0/IC7300-ICAP-Port-v1.0-EU-docs.zip). |
| Original firmware | Download and extract `7300_142.dat` from [Icom firmware 1.42](https://www.icomjapan.com/support/firmware_driver/4102/). |
| SD card | Use an SD card up to 2 GB or an SDHC card up to 32 GB. |
| Card reader | Use a computer with a compatible SD card reader. |

The generator uses only the Python standard library. No pip, virtualenv, compilers, QEMU, WSL or other tools are needed. The generator runs offline after you obtain the files.

### 03.1 Prepare the files on the computer

1. Extract the complete project archive to a folder on your computer.
2. Extract `7300_142.dat` from the Icom ZIP file.
3. Copy `7300_142.dat` to the extracted project folder beside `INSTALL.md`.

The project folder now contains `7300_142.dat` and the `firmware-patcher` folder. If a file is missing, check both archives before you continue.

## 04 Generate the firmware on Windows

1. In File Explorer, open the extracted project folder containing `7300_142.dat` and `firmware-patcher`. Click the address bar, type `powershell` and press **Enter**. PowerShell opens in that folder.

2. Check the Python version. Python **3.10 or later** is required.

   ```powershell
   python --version
   ```

   If `python` does not work, try this alternative:

   ```powershell
   py -3 --version
   ```

   Some Windows installations support `python` even when `py -3` fails. Use the command that reports Python 3.10 or later.

   If Python is not installed, install it with WinGet:

   ```powershell
   winget install -e --id Python.Python.3.12
   ```

   Alternatively, download a Windows installer for Python 3.10 or later from [python.org](https://www.python.org/downloads/windows/). In the traditional installer, select **Add Python to PATH** before starting the installation.

   After installation, close PowerShell and open it again in the project folder as described in step 1. Repeat the version check. If the version is older than 3.10, install a newer Python version and check again before continuing.

3. Calculate the original file checksum.

   ```powershell
   Get-FileHash .\7300_142.dat -Algorithm SHA256
   ```

4. Compare the checksum with the value below. If the values differ, stop.

   ```text
   8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32
   ```

5. Generate the modified firmware.

   ```powershell
   python .\firmware-patcher\generate.py 7300_142.dat 7300_999.dat
   ```

   If you used `py -3` for the version check, use this alternative:

   ```powershell
   py -3 .\firmware-patcher\generate.py 7300_142.dat 7300_999.dat
   ```

   Run only one of these generation commands. You do not need to run both.

6. Calculate the output file checksum.

   ```powershell
   Get-FileHash .\7300_999.dat -Algorithm SHA256
   ```

7. Compare the checksum with the value below. If the values differ, stop.

   ```text
   5ea3e60a571fde4a8f0c7be3780411cd411b9433481011935f1ad1183ea10314
   ```

The generator leaves `7300_142.dat` unchanged. The generator reports the checksum of `7300_999.dat`.

If a command fails, stop. See [Section 11](TROUBLESHOOTING.md#11-troubleshooting). Uppercase and lowercase letters in a checksum have the same meaning.

## 05 Generate the firmware on Linux

1. Open a terminal and use `cd` to go to the extracted project folder. For example:

   ```sh
   cd "$HOME/Downloads/IC7300-ICAP-Port"
   ```

   Replace the example path with the actual location of the folder containing `7300_142.dat` and `firmware-patcher`. Keep the quotes if the path contains spaces.

2. Check the Python version. Python **3.10 or later** is required.

   ```sh
   python3 --version
   ```

   If Python is not installed, use the command for your Linux distribution:

   | Distribution | Installation command |
   | --- | --- |
   | Debian / Ubuntu / Linux Mint | `sudo apt install python3` |
   | Fedora | `sudo dnf install python3` |
   | Arch Linux | `sudo pacman -S python` |
   | openSUSE | `sudo zypper install python3` |

   After installation, run `python3 --version` again. Older distributions may provide a version below 3.10. If so, stop and obtain Python 3.10 or later before continuing.

3. Calculate the original file checksum.

   ```sh
   sha256sum 7300_142.dat
   ```

4. Compare the checksum with the value for `7300_142.dat` in [Appendix A](TROUBLESHOOTING.md#appendix-a--file-checksums). If the values differ, stop.

5. Generate the modified firmware.

   ```sh
   python3 firmware-patcher/generate.py 7300_142.dat 7300_999.dat
   ```

   Run the generator as your normal user. Do not use `sudo` for this command.

6. Calculate the output file checksum.

   ```sh
   sha256sum 7300_999.dat
   ```

7. Compare the checksum with the value for `7300_999.dat` in [Appendix A](TROUBLESHOOTING.md#appendix-a--file-checksums). If the values differ, stop.

If a command fails, stop. See [Section 11](TROUBLESHOOTING.md#11-troubleshooting).

## 06 Prepare the SD card

**CAUTION — Formatting erases the files on the SD card.** Before you format the card, copy its files to your computer.

### 06.1 Format the card and copy the update file

1. Insert the SD card with the radio off.
2. Turn on the radio.
3. Open **MENU › SET › SD Card › Format**.
4. At **Format OK?**, touch **YES**.
5. After the **SD CARD** screen returns, turn off the radio.
6. Move the SD card to the computer.
7. Copy `7300_999.dat` to the `IC-7300` folder on the SD card.
8. Check the checksum of the copy against `7300_999.dat` in [Appendix A](TROUBLESHOOTING.md#appendix-a--file-checksums).
9. Eject the SD card on the computer.

For step 8, use the checksum command from Section 04 or 05 with the path to the file on the card.

If the `IC-7300` folder is missing or the checksum differs, stop. Add the SKIM files after the firmware update.

### 06.2 Check the final file locations

The top level of the card contains `IC-7300` and `homebrew`. Section 07.2 adds `homebrew` after the update.

```text
SD card root/
|-- IC-7300/
|   `-- 7300_999.dat
`-- homebrew/
    |-- SKIM.BIN
    `-- SKIM/
        |-- SKIM.CFG
        `-- SKIMDICT.BIN
```

`7300_999.dat` is the update file. `SKIM.BIN` is the application file. `SKIM.CFG` and `SKIMDICT.BIN` are the application data files.

**NOTE — Use the paths above.** Some comments in `SKIM.CFG` refer to the IC-705 and `SKIM.APP`. This release uses `SKIM.BIN`.

## 07 Install the firmware

**WARNING — Risk of electric shock or fire.** Do not connect AC power to the **DC13.8V** socket. See the [Icom IC-7300 Basic Manual](https://www.icomeurope.com/wp-content/uploads/2023/04/IC-7300_ENG_IM_Basic_9.pdf#page=8).

**CAUTION — Power loss during the update can make the radio inoperative.** Use a stable DC power supply.

During the update, keep the radio on. Keep the power supply connected. Keep the SD card in the radio.

### 07.1 Update the radio

Before you start, complete the checks in Sections 02 and 06. Read the [Icom 1.42 update instructions](https://www.icomjapan.com/support/firmware_driver/4102/).

**CAUTION — The update can reset settings and memories.** Save the backup when the radio asks.

1. Insert the SD card with the radio off.
2. Turn on the radio.
3. Open **MENU › SET › SD Card › Firmware Update**.
4. Scroll to the end of the precautions.
5. If you accept the precautions, touch **YES**.
6. At the backup prompt, touch **YES**.
7. If the backup fails, stop before you select the update file.
8. In the file list, touch **7300_999**.
9. Read the final precautions.
10. To start the update, touch **YES** for one second.
11. Wait until the radio restarts and shows the frequency screen.
12. Open **MENU › SET › SD Card**.
13. Check for **Homebrew Apps**. Scroll if necessary.

The radio shows **Firmware updating has completed.** and restarts automatically. It then shows the frequency screen.

If the update does not complete, see [Section 12](TROUBLESHOOTING.md#12-recovery-limitations). If **Homebrew Apps** is missing, see [Section 11](TROUBLESHOOTING.md#11-troubleshooting).

### 07.2 Copy the SKIM files

After the radio restarts and you find **Homebrew Apps**, do these steps.

1. Turn off the radio.
2. Move the SD card to the computer.
3. Copy the project folder `sdcard/homebrew` to the top level of the SD card.
4. Check the three SKIM file locations against the diagram in Section 06.
5. Eject the SD card on the computer.
6. Insert the SD card with the radio off.
7. Turn on the radio.

The radio reads the application list at startup. To open SKIM, go to [Section 08](OPERATION.md#08-start-skim).
