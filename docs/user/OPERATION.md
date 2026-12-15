# Operation

## 08 Start SKIM

SKIM decodes Morse code (CW) from received audio. It runs in **CW** and **CW-R**. Start SKIM while the radio is in receive.

### 08.1 Start from Homebrew Apps

1. Open **MENU › SET › SD Card**.
2. Touch **Homebrew Apps**.
3. Touch **SKIM**.

The radio selects **CW** and opens **DECODE** with the title **SKIM fork**. If the title does not appear, see [Section 11](TROUBLESHOOTING.md#11-troubleshooting).

### 08.2 Start from MODE

1. Touch the operating mode on the display.
2. On the **MODE** screen, touch **RTTY**.
3. If SKIM does not start, repeat steps 1 and 2 through **RTTY-R**.

The **RTTY** key cycles through **RTTY**, **RTTY-R** and SKIM. The first RTTY mode can depend on the last RTTY mode.

SKIM opens **DECODE** in **CW** or **CW-R**. If the cycle returns to **RTTY** without opening SKIM, see [Section 11](TROUBLESHOOTING.md#11-troubleshooting).

## 09 Operate SKIM

### 09.1 Read decoded text

1. Use the tuning dial to receive CW signals in the selected filter.
2. Read the decoded text on **DECODE**.

The default configuration decodes up to eight channels. Each channel follows a signal at a different audio tone. Noise can produce unwanted characters.

The **DECODE** spectrum and waterfall show received audio near **CW PITCH**. The spectrum shows only part of the configured tone search range.

| Control | Effect |
| --- | --- |
| **HOLD** | Touch **HOLD** to pause text updates. Touch **HOLD** again to resume text updates. |
| **EXIT** | Press **EXIT** to close **DECODE**. SKIM continues to decode in **CW** or **CW-R**. |

To open **DECODE** again after **EXIT**, press **MENU**. Touch the third icon in the top row. The icon can still show the keyer symbol.

### 09.2 Change the CW pitch

1. In **CW** or **CW-R**, press the **MULTI** control.
2. Touch **CW PITCH**.
3. Turn the **MULTI** control to set the pitch.

SKIM uses the radio's **CW PITCH** for frequency estimates during decoding. The **DECODE** spectrum moves with the pitch. The `pitch` setting supplies the initial value and fallback.

### 09.3 Stop SKIM

1. Touch the operating mode on the display.
2. On the **MODE** screen, touch **FM** or another mode outside **CW** and **CW-R**.

SKIM stops. If you select **FM**, the radio closes the SKIM **DECODE** screen.

## 10 Application configuration

`SKIM.CFG` is a plain-text file in `homebrew/SKIM`. SKIM reads the file at startup. Lines that start with `#` are comments.

| Setting | Shipped value | Effect |
| --- | --- | --- |
| `mode` | `multi` | Decode several signals. The `single` setting selects the strongest signal. |
| `det` | `thr` | Use the threshold detector. |
| `chans` | `8` | Set the maximum number of signals in `multi` mode. |
| `tmin`, `tmax` | `250`, `2500` | Set the lower and upper audio tone limits in Hz. |
| `tone` | `0` | Search for tones. A positive value selects one fixed tone in Hz. |
| `wpm` | `20` | Set the initial speed estimate in words per minute. |
| `pitch`, `cwr` | `600`, `0` | Set the initial pitch in Hz and the direction of the frequency offset. |
| `calls`, `clean`, `words` | `1`, `1`, `1` | Show detected call signs, reduce noise text and improve word spacing. |
| `pause`, `dcols` | `1500`, `40` | Set the pause before a text line ends, in milliseconds, and the line width. |
| `decode` | `1` | Send text to the radio's **DECODE** screen. |
| `log`, `logs` | `1`, `10` | Write one `SKIMnn.LOG` file per session and keep ten logs. |
| `spot` | `0` | Keep network reporting off. This release has no PSKReporter connection. |

Fewer channels reduce the number of signals that SKIM can decode at once. A smaller tone search range excludes tones outside its limits.

Keep the shipped values for initial use. Keep `spot=0`. Changing `cwr` to `1` reverses the frequency offset. A change to **CW-R** does not change `cwr` automatically.

### Suggested SKIM configuration

[Download Cristiano’s suggested SKIM.CFG](https://github.com/crisemme/IC7300-ICAP-Port/blob/main/docs/applications/skim/SKIM.CFG), tuned on his IC-7300. This optional file differs from the v1.0 release default listed above. To try it, turn off the radio, back up `homebrew/SKIM/SKIM.CFG` on the SD card, and replace it with the downloaded file using the same name.

### 10.1 Change a setting on your SD card

1. Stop SKIM.
2. Turn off the radio.
3. Move the SD card to the computer.
4. Make a backup of `SKIM.CFG`.
5. Edit the card's `SKIM.CFG` in a plain-text editor.
6. Save the file with the same name.
7. Eject the SD card on the computer.
8. Insert the SD card with the radio off.
9. Turn on the radio.
10. Start SKIM.

If the change gives an unwanted result, restore the backup before the next start. Keep the copy from the project archive as a reference.
