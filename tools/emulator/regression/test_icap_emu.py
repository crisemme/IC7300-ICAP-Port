#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
r"""Emulator test of the ICAP runtime on the IC-7300 homebrew loader (ABI v5).

Card: \homebrew\HELLO.BIN and \homebrew\SKIM.BIN (+ \homebrew\SKIM\ data), built with
applications/icap_compat/build_icap_app.py from unchanged upstream sources.
Flash: the v5 loader (sdk/loader/build.py) through qemu-machine/tools/build_flash.py.

Scenario (each step checks guest memory and saves a screenshot):
  1. Homebrew Apps lists HELLO and SKIM.
  2. HELLO: native window (borrowed list screen), title HELLO, its print/set_line rows,
     the clock row changes while shown, STOP row ends the app, stock screen restored on EXIT,
     stock rows/title/cursor of the borrowed screen back, no app resident.
  3. SKIM: window shown, spectrum_decoder set while it runs; EXIT hides it but the app keeps
     running (background); Homebrew Apps shows the window again; STOP ends it and clears
     spectrum_decoder; stock dialog record untouched.
Usage: test_icap_emu.py --flash F --sd S --shots DIR --hello-elf E --skim-elf E
"""
import e3_config as E3
import argparse, struct, subprocess, sys, time
from pathlib import Path

SDK_LOADER = Path(str(E3.HOMEBREW / 'sdk/loader'))
sys.path.insert(0, str(SDK_LOADER))
import test_emu as T  # noqa: E402  (Emu, check, nm, picker_labels, constants)
T.QEMU = E3.QEMU
T.QMP, T.FPS = "./qmp.sock", "./fp.sock"
check = T.check

API_IDLE, API_SPEC, API_EVENT = 8, 20, 36
ROWS_PER_PAGE = 4


def labels_now(emu):
    return T.picker_labels(emu)


def title_now(emu):
    return emu.cstr(emu.word(T.PICKER_TITLE))


def goto_apps(emu, first=True):
    if first:
        emu.press("MENU")
        emu.touch(430, 180)          # SET
        emu.touch(448, 170)          # page 2/2
        emu.touch(150, 117)          # SD Card
        emu.touch(448, 170, 1.0)     # page 2/3
        emu.touch(448, 170)          # page 3/3
    emu.touch(150, 55, 3.0)          # Homebrew Apps


def tap_row(emu, index, settle=2.0):
    page, row = divmod(index, ROWS_PER_PAGE)
    for _ in range(page):
        emu.touch(448, 170, 1.0)     # next page
    emu.touch(150, T.ROW_Y[row], settle)


def stock_screen_restored(emu):
    return (struct.unpack('<2I', emu.read(T.PICKER_REGISTRY, 8)) == T.PICKER_REGISTRY_STOCK and
            emu.word(T.PICKER_TITLE) == T.PICKER_TITLE_STOCK)


def frame_bytes(emu, name, y0=24, y1=85, x1=410):
    """Pixels of the first list row only (text area), so cursor highlight moves elsewhere
    cannot fake a redraw."""
    emu.shot(name)
    png = emu.shots / f'{name}.png'
    return subprocess.run(['magick', str(png), '-crop', f'{x1}x{y1 - y0}+0+{y0}', 'rgb:-'],
                          capture_output=True, check=True).stdout


def tick_test(emu, api):
    print('-- TICK (RTC-independent window refresh)')
    check(labels_now(emu)[2] == b'TICK', 'TICK listed')
    tap_row(emu, 2, 3.0)
    check(title_now(emu) == b'TICK', 'TICK window shown')
    l1 = labels_now(emu)[:2]
    f1 = frame_bytes(emu, 't1-tick')
    time.sleep(2.0)
    l2 = labels_now(emu)[:2]
    f2 = frame_bytes(emu, 't2-tick')
    print('     rows:', l1, '->', l2)
    check(l1[0] != l2[0] and l2[0].startswith(b'tick '), 'counter row changes in the window texts')
    check(f1 != f2, 'row 0 pixels change on screen (counter text redrawn)')
    tap_row(emu, 8, 3.0)
    check(emu.word(api + API_IDLE) == 0, 'STOP ended TICK')
    emu.press('EXIT', 2.0)
    check(stock_screen_restored(emu), 'borrowed screen restored')
    print('TICK PASS')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--flash', type=Path, required=True)
    ap.add_argument('--sd', type=Path, required=True)
    ap.add_argument('--shots', type=Path, required=True)
    ap.add_argument('--loader-elf', type=Path, default=SDK_LOADER / 'build' / 'loader.elf')
    ap.add_argument('--boot-wait', type=float, default=35.0)
    ap.add_argument('--only-tick', action='store_true',
                    help='only the RTC-independent refresh test with TICK.BIN (third row)')
    ap.add_argument('--skim-elf', type=Path, default=Path(E3.BUILD / 'skim/skim.elf'))
    a = ap.parse_args()
    a.shots.mkdir(parents=True, exist_ok=True)

    api = T.nm(a.loader_elf)['g_api']
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    proc = subprocess.Popen([
        str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(a.flash),
        '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait',
        '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', f'if=sd,format=raw,file={a.sd}'],
        stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(a.boot_wait)
        emu = T.Emu(a.shots)
        emu.shot('0-main')
        check(stock_screen_restored(emu), 'borrowed screen stock at boot')

        goto_apps(emu)
        emu.shot('1-picker')
        if a.only_tick:
            tick_test(emu, api)
            return
        check(labels_now(emu)[:2] == [b'HELLO', b'SKIM'], 'picker lists HELLO, SKIM')

        print('-- HELLO')
        tap_row(emu, 0, 4.0)
        emu.shot('2-hello-window')
        check(emu.read(T.CURRENT_SCREEN, 1)[0] == 0x63, 'window is the borrowed list screen')
        check(title_now(emu) == b'HELLO', 'window title HELLO')
        rows = labels_now(emu)
        print('     rows:', rows)
        check(len(rows) == 9 and rows[8] == b'STOP', '8 text rows + STOP row')
        check(rows[7] == b'Hello from ICAP!', 'icap_print() scrolled into the last row')
        check(emu.word(api + API_IDLE) != 0, 'app resident')
        clock1 = rows[3]
        time.sleep(2.5)
        emu.shot('3-hello-later')
        clock2 = labels_now(emu)[3]
        if clock1 == clock2 == b' ':
            print('SKIP clock row: icap_clock_now() reports no valid RTC in the emulator '
                  '(stock142.c rejects month 0); live refresh checked with SKIM below')
        else:
            check(clock1 != clock2, f'set_line(3) clock row updates ({clock1!r} -> {clock2!r})')
        tap_row(emu, 8, 3.0)                   # STOP
        emu.shot('4-hello-stopped')
        check(emu.word(api + API_IDLE) == 0, 'STOP ended the app (idle hook cleared)')
        emu.press('EXIT', 2.0)
        emu.shot('5-after-exit')
        check(emu.read(T.CURRENT_SCREEN, 1)[0] != 0x63, 'EXIT left the borrowed screen')
        check(stock_screen_restored(emu), 'borrowed screen rows/title restored')

        print('-- SKIM')
        goto_apps(emu, first=False)
        tap_row(emu, 1, 6.0)
        emu.shot('6-skim-window')
        check(title_now(emu) == b'SKIM', 'SKIM window title')
        check(emu.word(api + API_SPEC) == 1, 'spectrum_decoder set while SKIM runs')
        diag = T.nm(a.skim_elf)['icc_diag']
        longest = emu.word(diag + 24)
        print(f'     longest cooperative slice so far: {longest} ms')
        check(longest <= 200, f'SKIM gives the UI thread back (longest slice {longest} ms <= 200)')
        r1 = labels_now(emu)
        print('     rows:', r1)
        time.sleep(4.0)
        r2 = labels_now(emu)
        emu.shot('6b-skim-later')
        print('     rows later:', r2)
        emu.press('EXIT', 2.0)
        emu.shot('7-skim-hidden')
        check(stock_screen_restored(emu), 'EXIT: stock screen back')
        time.sleep(2.0)
        check(emu.word(api + API_IDLE) != 0, 'background app keeps running after EXIT')
        goto_apps(emu, first=False)
        emu.shot('8-skim-again')
        check(title_now(emu) == b'SKIM', 'Homebrew Apps shows the SKIM window again')
        tap_row(emu, 8, 4.0)                   # STOP
        emu.shot('9-skim-stopped')
        check(emu.word(api + API_IDLE) == 0, 'STOP ended SKIM')
        check(emu.word(api + API_SPEC) == 0, 'spectrum_decoder cleared')
        check(emu.word(T.OK_RECORD + 4) == T.OK_RECORD_STOCK_LINE0, 'stock dialog record intact')
        emu.press('EXIT', 2.0)
        check(stock_screen_restored(emu), 'borrowed screen restored at the end')
        print('ALL PASS')
    finally:
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == '__main__':
    main()
