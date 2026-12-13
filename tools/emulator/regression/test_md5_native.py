#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""MD5 native-integration regression (QEMU). Reproduces and guards the two MD4 hardware defects
(owner report 2026-12-12) and the MD5 consolidation rules:
  1. RTTY reachability: with no registered decoder the RTTY key is exactly stock (compared with
     the stock 1.42 flash); with one or several decoders the cycle is RTTY -> RTTY-R -> decoders
     -> normal RTTY (MD4: the wrap landed on RTTY-R and normal RTTY was lost).
  2. DECODE buffer ownership: the native buffer (0x20397166, 0x5ef bytes incl. index and line
     state) and the HOLD bit are byte-identical to the pre-launch snapshot after every end of
     ownership: wrap to RTTY (window kept open), incompatible mode (window closed), decoder to
     decoder transitions, failed launch, repeated launches, a legacy MD4 binary with credit.
  3. Titles: manifest decoder_title while SKIM owns the DECODE, rendered inside the title bar;
     default "<NAME> DECODE" for apps without one (legacy MD4 SKIM); stock "RTTY DECODE" after.
  4. Native DECODE window: persists across mode changes until EXIT (stock behaviour), with and
     without a card; SKIM's own window survives CW <-> CW-R.
Usage: test_md5_native.py --out BUILD [--md4 BUILD_MD4] [--stock FLASH]"""
import e3_config as E3
import argparse, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
from test_skim_cw import cw_wav
from PIL import Image
T = I.T
RF = {0: 'LSB', 1: 'USB', 2: 'CW', 3: 'CW-R', 4: 'RTTY', 5: 'RTTY-R', 6: 'AM', 7: 'FM', 9: 'USB-D'}
BUF, BUFLEN, FLAGS, TITLE_PTR, TITLE_STOCK = 0x20397166, 0x5ef, 0x2039005c, 0x2032b040, 0x2035e344
SSB, CW, RTTY, AM, FM = (70, 185), (195, 185), (320, 185), (70, 240), (195, 240)
res = []


def check(c, w):
    res.append(bool(c)); print(('PASS ' if c else 'FAIL ') + w, flush=True)


def make_card(path, files, data=True):
    path.unlink(missing_ok=True)
    env = {**__import__('os').environ, 'PATH': '/usr/sbin:/sbin:' + __import__('os').environ['PATH']}
    subprocess.run([sys.executable, str(E3.HOMEBREW / 'qemu-machine/tools/build_sdcard.py'), '-o', str(path),
                    '--size-mb', '64'], check=True, capture_output=True, env=env)
    img = f'{path}@@1M'
    subprocess.run(['mmd', '-i', img, '::homebrew', '::homebrew/SKIM'], check=True)
    for n, data_ in files.items():
        f = Path('./md5n') / n; f.parent.mkdir(exist_ok=True); f.write_bytes(data_)
        subprocess.run(['mcopy', '-i', img, str(f), '::homebrew/'], check=True)
    if data:
        ref = Path(E3.SKIM_DATA)
        subprocess.run(['mcopy', '-i', img, str(ref / 'SKIM.CFG'), str(ref / 'SKIMDICT.BIN'), '::homebrew/SKIM/'], check=True)


class Radio:
    def __init__(self, flash, card, shots, L=None, gdb_port=None):
        self.flash, self.card, self.L, self.gdb_port = flash, card, L, gdb_port
        shots.mkdir(parents=True, exist_ok=True)
        self.shots = shots

    def __enter__(self):
        for p in (T.QMP, T.FPS):
            Path(p).unlink(missing_ok=True)
        drive = ['-drive', f'if=sd,format=raw,file={self.card}'] if self.card else []
        if self.gdb_port:
            drive += ['-gdb', f'tcp:127.0.0.1:{self.gdb_port}']
        self.q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
            '-kernel', str(self.flash), '-global', f"rza1h-riic.image={E3.EEPROM}",
            '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off'] + drive,
            stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(40)
        self.emu = T.Emu(self.shots)
        return self

    def __exit__(self, *a):
        self.q.terminate(); self.q.wait()

    def b(self, a): return self.emu.read(a, 1)[0]
    def rf(self): return RF.get(self.b(0x203902e8) >> 4, '?') if not (self.b(0x203902e9) & 1) else RF.get((self.b(0x203902e8) >> 4) + 8, '?')
    def scr(self): return self.b(0x203de17f)
    def title(self): return self.emu.cstr(self.emu.word(TITLE_PTR))
    def title_stock(self): return self.emu.word(TITLE_PTR) == TITLE_STOCK
    def sel(self): return self.emu.word(self.L['g_sel'])
    def idle(self): return self.emu.word(self.L['g_api'] + 8) != 0
    def btn(self, xy, t=3.0): self.emu.touch(100, 15, 1.5); self.emu.touch(*xy, t)
    def key_rtty(self, t=6.0): self.btn(RTTY, t); return self.rf()

    def state(self):
        """Native buffer bytes + HOLD bit."""
        sq = T.qmp_open(T.QMP)
        T.qmp_cmd(sq, 'human-monitor-command', **{'command-line': f'pmemsave {BUF:#x} {BUFLEN:#x} "./md5n_buf.bin"'})
        sq.close(); time.sleep(0.5)
        return Path('./md5n_buf.bin').read_bytes(), self.b(FLAGS) & 2

    def text(self):
        return self.state()[0][:757].split(b'\0')[0].decode('latin-1')

    def wait_app_end(self, s=15):
        t0 = time.time()
        while time.time() - t0 < s:
            if not self.idle():
                return True
            time.sleep(0.5)
        return False

    def audio(self, wav):
        sq = T.qmp_open(T.QMP)
        T.qmp_cmd(sq, 'qom-set', path='/machine/ssif', property='af-file', value=f'{wav},gain=1,loop' if wav else '')
        sq.close()

    def poke8(self, addr, val):
        """Test-only controlled memory initialization through the QEMU gdb stub (attach, write one
        byte, detach: the VM is paused only for the write)."""
        r = subprocess.run(['gdb-multiarch', '-nx', '-batch', '-ex', 'set architecture arm',
                            '-ex', f'target remote 127.0.0.1:{self.gdb_port}',
                            '-ex', f'set {{unsigned char}}{addr:#x} = {val}', '-ex', 'detach'],
                           capture_output=True, text=True, timeout=60)
        return r.returncode == 0

    def long_clr(self, hold=3.0):
        """Stock CLR softkey of the DECODE: the IC-7300 clears only on a long press (>= 2 s on the
        radio); a sustained touch-down, then release."""
        self.emu.touch(240, 255, 1.5, hold=hold)

    def open_native_decode(self):
        self.emu.press('MENU', 1.5); self.emu.touch(240, 80, 3.0)


GEN = 0x5ec


def restored(cur, b0):
    """Native content back (MD5 rule): every byte of the 0x5ef region but the clear generation is
    the snapshot, the HOLD bit too; the generation moved on (never restored: ABA, see loader)."""
    (c, h), (o, h0) = cur, b0
    return h == h0 and c[:GEN] == o[:GEN] and c[GEN + 1:] == o[GEN + 1:] and c[GEN] != o[GEN]


SKIM_TITLE_X = (204, 276)        # "SKIM fork" in the DECODE title bar (QEMU framebuffer)


def fb_skim_title(r, name):
    """Framebuffer check: the SKIM DECODE title is really on screen (not only screen id 10)."""
    r.emu.shot(name)
    lo, hi = title_extent(r.shots / f'{name}.png')
    return lo is not None and abs(lo - SKIM_TITLE_X[0]) <= 2 and abs(hi - SKIM_TITLE_X[1]) <= 2


def rtty_sequences(r):
    """Stock-comparable key sequences: from SSB four presses, then from CW three presses."""
    r.btn(SSB); a = [r.rf()] + [r.key_rtty(4.0) for _ in range(4)]
    r.btn(CW); b = [r.rf()] + [r.key_rtty(4.0) for _ in range(3)]
    return a, b


def native_persistence(r, what):
    r.btn(SSB); r.btn(RTTY, 4.0)
    if r.rf() != 'RTTY':
        r.btn(RTTY, 4.0)
    r.open_native_decode()
    s = [r.scr()]
    r.btn(CW, 4.0); s.append(r.scr()); r.btn(AM, 4.0); s.append(r.scr())
    r.emu.press('EXIT', 2.0); s.append(r.scr())
    check(s[:3] == [10, 10, 10] and s[3] != 10, f'{what}: native RTTY DECODE persists CW/AM until EXIT, EXIT closes it {s}')


def title_extent(png):
    im = Image.open(png).convert('RGB'); w, h = im.size
    xs = [x for x in range(w) for y in range(148, 166) if min(im.getpixel((x, y))) > 170]
    return (min(xs), max(xs)) if xs else (None, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--md4', type=Path, default=Path(E3.MD4_BUILD))
    ap.add_argument('--stock', type=Path, default=Path(E3.STOCK_FLASH))
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    O = a.out; flash = O / 'emu' / 'flash.bin'
    L = T.nm(O / 'loader-build' / 'loader.elf')
    shots = O / 'shots-md5'
    skim = (O / 'skim' / 'SKIM.BIN').read_bytes()
    wav = Path('./md5n_cw.wav'); cw_wav(wav, 'CQ CQ DE IZ0IEN IZ0IEN K')
    want = lambda k: not a.only or k in a.only.split(',')

    # 1. no decoder: MD5 identical to stock 1.42 (blank card and no card)
    if want('stock'):
        card = Path('./md5n_blank.img'); make_card(card, {}, data=False)
        with Radio(a.stock, card, shots / 'stock') as r:
            ref = rtty_sequences(r); native_persistence(r, 'stock 1.42, blank card')
        with Radio(flash, card, shots / 'none', L) as r:
            got = rtty_sequences(r); native_persistence(r, 'MD5, blank card')
        print('     stock', ref, '\n     md5  ', got)
        check(got == ref and ref[0][1:] == ['RTTY', 'RTTY-R', 'RTTY', 'RTTY-R'] and ref[1][1:] == ['RTTY-R', 'RTTY', 'RTTY-R'],
              'no registered decoder: RTTY key sequences identical to stock 1.42 (RTTY <-> RTTY-R)')
        with Radio(flash, None, shots / 'nosd', L) as r:
            got = rtty_sequences(r); native_persistence(r, 'MD5, no card')
        check(got == ref, f'no card: RTTY key sequences identical to stock 1.42 {got}')

    # 2. one decoder (SKIM): cycle, ownership, title, lifecycle
    if want('one'):
        card = Path('./md5n_skim.img'); make_card(card, {'SKIM.BIN': skim})
        with Radio(flash, card, shots / 'one', L) as r:
            b0 = r.state(); t_taken = lambda: r.emu.word(L['g_snap_taken']); t_rest = lambda: r.emu.word(L['g_snap_restored'])
            check(b'RTTY Encode/Decode Monitor' in b0[0] and r.title_stock(), 'boot: stock banner in the native buffer, stock title')
            r.btn(SSB); seq = [r.key_rtty(4.0), r.key_rtty(4.0), r.key_rtty(8.0)]
            check(seq == ['RTTY', 'RTTY-R', 'CW'] and r.sel() == 1 and r.scr() == 10 and r.idle(),
                  f'SSB: RTTY -> RTTY-R -> SKIM (CW, DECODE open, running) {seq}')
            check(r.title() == b'SKIM fork', f'SKIM title from the manifest ({r.title()!r})')
            t = r.text()
            check('RTTY Encode' not in t and 'EA5JLJ' not in t, f'SKIM start: banner cleared, no credit line ({t[:40]!r})')
            r.audio(wav); time.sleep(40); r.audio(None)
            t = r.text(); r.emu.shot('skim-title')
            check('CQ' in t and 'IZ0IEN' in t, f'SKIM decodes into the owned buffer ({t[-60:]!r})')
            lo, hi = title_extent(shots / 'one' / 'skim-title.png')
            check(lo is not None and lo >= 62 and hi <= 470 and abs((lo + hi) / 2 - 240) <= 6,
                  f'title "SKIM fork" rendered inside the title bar, centred, clear of the TX tag (x {lo}..{hi})')
            r.btn(CW, 4.0)              # CW -> CW-R (MODE CW key toggles)
            check(r.rf() == 'CW-R' and r.sel() == 1 and r.idle() and r.scr() == 10, 'CW -> CW-R: SKIM and its DECODE window stay')
            r.btn(CW, 4.0)
            check(r.rf() == 'CW' and r.sel() == 1 and r.idle() and r.scr() == 10, 'CW-R -> CW: SKIM and its DECODE window stay')
            n0 = t_taken()
            seq = r.key_rtty(6.0); ended = r.wait_app_end()
            check(seq == 'RTTY' and r.sel() == 0 and ended and r.scr() == 10 and r.title_stock(),
                  f'wrap: SKIM -> normal RTTY, app ended, DECODE kept open as the native one, stock title ({seq}, scr {r.scr()})')
            time.sleep(1.0); r.emu.shot('native-after-wrap')
            check(restored(r.state(), b0), 'wrap: native buffer and HOLD restored (content byte-identical, generation advanced)')
            seq = [r.key_rtty(4.0), r.key_rtty(8.0)]
            check(seq == ['RTTY-R', 'CW'] and r.sel() == 1, f'cycle again: RTTY -> RTTY-R -> SKIM {seq}')
            r.btn(FM, 6.0); ended = r.wait_app_end()
            check(r.rf() == 'FM' and r.sel() == 0 and ended and r.scr() != 10 and r.title_stock(),
                  f'SKIM -> FM: app ended, its DECODE window closed, stock title (scr {r.scr()})')
            check(restored(r.state(), b0), 'FM: native buffer and HOLD restored (content byte-identical, generation advanced)')
            r.btn(CW); seq = [r.key_rtty(4.0), r.key_rtty(8.0), r.key_rtty(6.0)]
            r.wait_app_end()
            check(seq == ['RTTY-R', 'CW', 'RTTY'], f'from CW with RTTY-R as last variant: RTTY-R -> SKIM -> RTTY {seq}')
            ok = True
            for i in range(3):          # repeated launches cannot overwrite the native snapshot
                s1 = r.key_rtty(4.0); s2 = r.key_rtty(8.0); r.audio(wav); time.sleep(12); r.audio(None)
                fb = fb_skim_title(r, f'repeat-{i}')
                s3 = r.key_rtty(6.0); e = r.wait_app_end(); time.sleep(1.0)
                ok &= (s1, s2, s3) == ('RTTY-R', 'CW', 'RTTY') and e and fb and restored(r.state(), b0)
            check(ok, '3 repeated SKIM launches/terminations: SKIM title really displayed (framebuffer) and native buffer restored each time')
            check(t_taken() - n0 == 5 and r.emu.word(L['g_dec_snap_valid']) & 0xff == 0,
                  f'one snapshot per ownership (5 since the first), none pending (taken {t_taken()}, restored {t_rest()})')
            check(t_taken() == t_rest(), f'every snapshot restored (taken {t_taken()}, restored {t_rest()})')
            native_persistence(r, 'MD5 with SKIM card, no decoder selected')

    # 3. several decoders: full cycle, transitions, single snapshot
    if want('multi'):
        card = Path('./md5n_multi.img'); shutil.copy(O / 'emu' / 'sdcard.img', card)
        with Radio(flash, f'{card}', shots / 'multi', L) as r:
            b0 = r.state(); n = r.emu.word(L['g_dec_count'])
            # from CW (KEEP decoders without rf_activate are reachable only from a compatible
            # pre-sequence mode, as in test_mode_cycle): RTTY key until RTTY-R
            r.btn(CW); seq = [r.key_rtty(4.0)]
            if seq[-1] != 'RTTY-R':
                seq.append(r.key_rtty(4.0))
            seq = seq[-2:] if len(seq) == 2 else ['RTTY'] + seq
            sels = []
            for i in range(n):
                r.key_rtty(8.0); sels.append(r.sel())
            last = r.key_rtty(6.0); r.wait_app_end(); time.sleep(1.0)
            print('     registry', n, 'selections', sels)
            check(seq == ['RTTY', 'RTTY-R'] and sels == list(range(1, n + 1)) and last == 'RTTY' and r.sel() == 0,
                  f'{n} decoders: RTTY -> RTTY-R -> D1..D{n} -> normal RTTY')
            check(r.emu.word(L['g_snap_taken']) == 1 and r.emu.word(L['g_snap_restored']) == 1,
                  'decoder-to-decoder transitions keep one snapshot (taken 1, restored 1)')
            check(restored(r.state(), b0), 'after the whole cycle: native buffer and HOLD restored (content byte-identical, generation advanced)')

    # 4. legacy MD4 binary (credit injection during its run is accepted; nothing survives)
    if want('legacy'):
        card = Path('./md5n_legacy.img'); make_card(card, {'SKIM.BIN': (a.md4 / 'skim' / 'SKIM.BIN').read_bytes()})
        with Radio(flash, card, shots / 'legacy', L) as r:
            b0 = r.state()
            r.btn(SSB); seq = [r.key_rtty(4.0), r.key_rtty(4.0), r.key_rtty(8.0)]
            time.sleep(3); t = r.text()
            check(seq == ['RTTY', 'RTTY-R', 'CW'] and r.idle() and r.title() == b'SKIM DECODE',
                  f'MD4 SKIM.BIN (trailer v2) on MD5: registered, runs, default title "SKIM DECODE" {seq}')
            print('     legacy text', repr(t[:60]))
            last = r.key_rtty(6.0); r.wait_app_end(); time.sleep(1.0)
            check(last == 'RTTY' and restored(r.state(), b0), 'MD4 SKIM.BIN: after the wrap the native buffer is the boot snapshot (no credit survives)')

    # 5. failed launch: registered decoder whose image is refused at load
    if want('fail'):
        x = bytearray((O / 'xdec' / 'XDEC.BIN').read_bytes()); x[0] ^= 0xff   # header magic broken, trailer intact
        card = Path('./md5n_fail.img'); make_card(card, {'SKIM.BIN': skim, 'XBAD.BIN': bytes(x)})
        with Radio(flash, card, shots / 'fail', L) as r:
            b0 = r.state()
            r.btn(SSB); seq = [r.key_rtty(4.0), r.key_rtty(4.0), r.key_rtty(8.0)]
            r.audio(wav); time.sleep(12); r.audio(None)
            r.key_rtty(8.0); time.sleep(2.0)       # SKIM -> XDA of XBAD.BIN: load refused
            check(r.sel() == 0 and not r.idle() and r.title_stock(), f'failed launch: nothing selected or running, stock title {seq}')
            check(restored(r.state(), b0), 'failed launch after a SKIM transition: native buffer restored (content byte-identical, generation advanced)')
            check(r.emu.word(L['g_snap_taken']) == r.emu.word(L['g_snap_restored']), 'failed launch: snapshot restored')

    # 6. clear generation (+0x5ec): the native CLR mechanism, then the uint8 boundary
    if want('gen'):
        card = Path('./md5n_gen.img'); make_card(card, {'SKIM.BIN': skim})
        with Radio(flash, card, shots / 'gen', L, gdb_port=1236) as r:
            gen = lambda: r.b(BUF + GEN)
            idx = lambda: int.from_bytes(r.emu.read(BUF + 0x5ea, 2), 'little')
            r.btn(SSB); r.key_rtty(4.0)
            if r.rf() != 'RTTY':
                r.key_rtty(4.0)
            r.open_native_decode()
            g0, i0 = gen(), idx()
            r.emu.touch(240, 255, 1.5)            # short tap: stock ignores it
            g1, i1 = gen(), idx()
            r.long_clr()                          # long press: stock CLR
            g2, i2 = gen(), idx()
            r.long_clr()                          # long press on the already empty buffer
            g3, i3 = gen(), idx()
            print(f'     native CLR: start gen {g0} idx {i0}; short tap gen {g1} idx {i1}; long press gen {g2} idx {i2}; '
                  f'long press on empty buffer gen {g3} idx {i3}', flush=True)
            check(g1 == g0 and i1 == i0, 'native CLR: a short tap does not clear (stock long-press semantics)')
            check(g2 == (g0 + 1) & 0xff and i2 == 0, 'native CLR long press: buffer cleared, generation + 1')
            check(g3 == (g2 + 1) & 0xff, f'native CLR long press on an empty buffer also advances the generation ({g2} -> {g3})')
            r.emu.press('EXIT', 2.0)
            # boundary value: controlled memory initialization (test only), then the real paths
            ok = r.poke8(BUF + GEN, 254); time.sleep(1.0)
            ready = ok and gen() == 254
            check(ready, f'SETUP (mandatory): generation set to 254 through the gdb stub (read back {gen()})')
            if ready:
                b0 = r.state()
                seq = [r.key_rtty(4.0), r.key_rtty(8.0)]
                ga = gen()
                fa = fb_skim_title(r, 'gen-skim-255')
                print(f'     SKIM start: seq {seq} gen {ga} fb {fa}', flush=True)
                check(seq == ['RTTY-R', 'CW'] and ga == 255, f'SKIM start: loader-driven stock CLR 254 -> 255 (gen {ga})')
                check(fa, 'SKIM start at generation 255: SKIM DECODE title on the framebuffer')
                r.audio(wav); time.sleep(15); r.audio(None)
                last = r.key_rtty(6.0); r.wait_app_end(); time.sleep(1.5)
                gb = gen(); cur = r.state()
                print(f'     wrap: {last} gen {gb}', flush=True)
                check(last == 'RTTY' and gb == 0, f'end of ownership: generation 255 -> 0 (uint8 wrap) (gen {gb})')
                check(cur[1] == b0[1] and cur[0][:GEN] == b0[0][:GEN] and cur[0][GEN + 1:] == b0[0][GEN + 1:],
                      'end of ownership at the boundary: native content and HOLD byte-identical')
                seq = [r.key_rtty(4.0), r.key_rtty(8.0)]
                gc = gen()
                r.audio(wav); time.sleep(30); r.audio(None)
                t = r.text(); fc = fb_skim_title(r, 'gen-skim-again')
                print(f'     next start: seq {seq} gen {gc} fb {fc} text {t[-40:]!r}', flush=True)
                check(seq == ['RTTY-R', 'CW'] and gc == 1, f'next SKIM start after the wrap: generation 0 -> 1 (gen {gc})')
                check(fc, 'next SKIM start after the wrap: display updated (framebuffer title)')
                check('CQ' in t and 'IZ0IEN' in t, 'next SKIM start after the wrap: decoding into the native DECODE')
                r.key_rtty(6.0); r.wait_app_end()

    print(f'{sum(res)}/{len(res)} PASS' if all(res) else f'{sum(res)}/{len(res)} ({len(res) - sum(res)} FAIL)')
    sys.exit(0 if all(res) else 1)


if __name__ == '__main__':
    main()
