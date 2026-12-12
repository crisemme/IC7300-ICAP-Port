# Service compatibility reference

Frozen runtime `be99496a07555744722bbfa554a2a2fb63ca51f1`, original SQ6EMM `struct icap_svc` / SDK ABI 3. S = supported in the exercised implementation, P = partial, U = unsupported. STATIC VERIFIED means source binding verified; QEMU evidence covers exercised paths, not every input. Hardware coverage is only the scoped [owner milestone](../validation/001-first-physical-hardware-validation.md).

| Original interface/capability | IC-7300 implementation and status | Differences / required app adaptation | Evidence |
| --- | --- | --- | --- |
| Service identity / `ICAP_HAS` | S: `radio_id=0x7300`, sized table | Probe capabilities; two-model ternaries can mislabel 7300 | STATIC VERIFIED initializer, HELLO QEMU |
| `heap_base`, `heap_size`, `mem_info` | S: 384 KiB allocated heap, bounds/stack report | Fit app plus separate task stack in inherited memory; allocation can fail | STATIC VERIFIED, task fixtures QEMU |
| `print`, `set_line`, `clear` | P: native borrowed window callbacks | Static text/STOP/restore tested; arbitrary live redraw not established | M1 QEMU; live-redraw limitation recorded |
| `sleep_ms`, `yield`, `tick_ms` | S: stock RTX delay and HB milliseconds | App priority below stock tasks; yield does not render UI | STATIC VERIFIED; TICK/WORK QEMU |
| `should_stop`, `task_id` | S: supervisor stop flag and actual RTX task ID | Poll STOP frequently; release owned resources; forced teardown has I/O gate | RTX/kill_io QEMU |
| `radio_state` | P: 1.42 state/frequency readers | Native modes mapped to ICAP classes; no general RF parity | STATIC VERIFIED; mode/SKIM QEMU |
| `clock_now` | P: stock RTC conversion | Wrong physical timestamps observed; avoid reliance on UTC accuracy | HELLO QEMU cannot validate real RTC; owner logs |
| `f_open`, `f_read`, `f_write`, `f_close`, `remove` | P: stock SD RPC, four descriptors, restricted leaf names | 8.3 names; no arbitrary subpaths; write truncates; root/radio/app prefixes | XFIO and kill_io QEMU; unresolved occasional I/O error |
| `audio_read`, `audio_rate` | S: stateful 12→8 kHz bridge, rate 8000 | Handle empty reads, overruns and stream resets; no timing equivalence to 705 | Synthetic CW QEMU; physical one-channel decoding |
| `decode_out` | P: native queued text / HOLD | Decoder context required; queue can drop output; native tuning bar unresolved | decode_ui 9/9 QEMU |
| `popup` | P: native UI callback | Runs via UI thread, not direct app rendering | STATIC VERIFIED, M1 QEMU |
| `mode` / `icap_mode()` | S: validated ABI 6 launch slot/name | Ordinary launch has no selected decoder; BIN metadata must agree | ABI6/appmeta/launch QEMU |
| `@FREQ` | S: `f=<Hz> rx=main trv=0` | Single main receiver; no transverter claim | STATIC VERIFIED, decoder/file exercise QEMU |
| `@MYCALL` | S: native MY CALL text | Trimmed/validated stock field | STATIC VERIFIED, file wrappers QEMU scoped |
| `@MYLOC` | P: empty line | No position source; treat as no valid location | STATIC VERIFIED empty result |
| `@MODECFG` | P: decoder name, `sub=- pskr=0`, optional pitch, generation | Only decoder starts; parse by key and tolerate unknown fields | Pitch 5/5, launch 19/19 QEMU |
| `@CLOCK`, `@TX`, `@SPOT`, other virtual names | U: `ICAP_E_NAME` | Probe/fallback; PSKReporter transport unavailable | STATIC VERIFIED rejection |
| `tx_begin`, `tx_audio_write`, `tx_end` | U: absent slots | No app-generated TX; native radio TX is separate | STATIC VERIFIED table; exhaustive physical interlocks NOT TESTED |
| `net_status` and network operations through `net_error` | U: absent slots | SDK generally returns NOSYS; `net_error` returns 0, not connectivity | STATIC VERIFIED; no network validation |
| IC-705 WLAN / GPS / Bluetooth | U: no corresponding platform services | Networking and live position require redesign; Bluetooth not exposed by this contract | Hardware/service inventory, STATIC VERIFIED |
| IC-705 144/430 MHz and WFM expectations | U: no equivalent 7300 functionality | Restrict app assumptions to IC-7300 capabilities; do not copy RF tables | Cross-model analysis, STATIC VERIFIED scope |

Unsupported does not mean disabled native radio hardware. In particular, stock PTT/TX was observed by the owner while ICAP TX slots remained absent. Matching a native function is insufficient to add a service without ABI, state, ownership and safety analysis.
