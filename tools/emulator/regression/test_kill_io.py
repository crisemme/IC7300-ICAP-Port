#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""M2: forced termination of the RTX app task during stock file I/O (QEMU + gdbstub).
XKIO reads a 32 KB file into kio_buf forever and ignores STOP, so the 3 s kill lands while the
task is inside the file RPC most of the time. Checks:
 - CPU writes into kio_buf after the kill (access watchpoint on its last word, logging slot 12);
 - any write (CPU or DMA) into kio_buf during 2 s after the kill (sentinel pattern written by gdb);
 - the global "RPC wait" flag 0x203901d8 after the kill;
 - stock file service still works afterwards (XFIO: verified round trips, no errors).
Usage: test_kill_io.py [--out DIR] [--loader-elf ELF] [--reps N]"""
import e3_config as E3
import argparse, re, struct, subprocess, sys, time, signal
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I
import test_rtx_emu as R
T = I.T
RPC_WAIT_FLAG = 0x203901d8
LEN = 32768


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    ap.add_argument('--reps', type=int, default=3)
    a = ap.parse_args()
    ls = T.nm(a.loader_elf)
    api, table, pool = ls['g_api'], ls['hb_rtx_active_tcb'], ls['hb_rtx_tcb_pool']
    ks = T.nm(a.out / 'xkio' / 'xkio.elf')
    buf = ks['kio_buf']
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    D = a.out / 'emu'
    q = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none', '-serial', 'none',
        '-kernel', str(D / 'flash.bin'), '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait', '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', f"if=sd,format=raw,file={D / 'sdcard.img'}", '-gdb', 'tcp:127.0.0.1:1234'], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(35)
        emu = T.Emu(a.out / 'shots-rtx')
        base_free = R.rtx_state(emu, table, pool)[2]
        first = True
        for rep in range(a.reps):
            print(f'-- kill during I/O, rep {rep + 1}', flush=True)
            gdbs = f"""set pagination off
set confirm off
set architecture armv7
target remote 127.0.0.1:1234
awatch *(unsigned int*){buf + LEN - 4:#x}
commands
silent
printf "@@W slot12=%08x run=%08x pc=%08x\\n", *(unsigned int*){table + 44:#x}, *(unsigned int*){R.OS_TSK:#x}, $pc
continue
end
continue
echo @@PHASE2\\n
delete
python
inf = gdb.selected_inferior()
inf.write_memory({buf:#x}, b"\\xa5" * {LEN})
print("@@SENTINEL written")
end
continue
echo @@PHASE3\\n
python
inf = gdb.selected_inferior()
m = inf.read_memory({buf:#x}, {LEN}).tobytes()
print("@@CHANGED", sum(1 for x in m if x != 0xa5))
end
detach
"""
            Path('./kio.gdb').write_text(gdbs)
            log = open('./kio_gdb.log', 'w')
            R.launch(emu, 'XKIO', 2.0, first=first); first = False
            g = subprocess.Popen(['gdb-multiarch', '-nx', '-batch', '-x', './kio.gdb'], stdout=log, stderr=subprocess.STDOUT)
            time.sleep(2.0)
            rounds = emu.word(ks['kio_rounds'])
            R.I.tap_row(emu, 8, 0.0) if False else None
            for _ in range(2):
                emu.touch(448, 170, 1.0)
            emu.touch(150, T.ROW_Y[0], 0.0)                     # STOP (ignored)
            t0 = time.time()
            while emu.word(table + 44) and time.time() - t0 < 10:
                time.sleep(0.05)
            dt = time.time() - t0
            print(f'     rounds before STOP {rounds}; slot 12 released after {dt:.1f} s', flush=True)
            time.sleep(1.0)
            g.send_signal(signal.SIGINT)                         # -> phase 2: sentinel
            t1 = time.time()
            while '@@SENTINEL' not in Path('./kio_gdb.log').read_text() and time.time() - t1 < 15:
                time.sleep(0.2)
            time.sleep(2.0)
            g.send_signal(signal.SIGINT)                         # -> phase 3: compare
            try:
                g.wait(timeout=20)
            except subprocess.TimeoutExpired:
                g.kill()
            out = Path('./kio_gdb.log').read_text()
            hits = re.findall(r'@@W slot12=([0-9a-f]+) run=([0-9a-f]+) pc=([0-9a-f]+)', out)
            late = [h for h in hits if int(h[0], 16) == 0]
            ch = re.search(r'@@CHANGED (\d+)', out)
            flag = emu.word(RPC_WAIT_FLAG)
            print(f'     watch hits while alive {len(hits) - len(late)}, after kill {len(late)} {late[:3]}', flush=True)
            print(f'     bytes changed in released kio_buf within 2 s: {ch.group(1) if ch else "?"}; RPC wait flag {flag}', flush=True)
            R.check(not late, 'no CPU write into the released app buffer after the kill')
            R.check(ch is not None and ch.group(1) == '0', 'no write (CPU/DMA) into the released buffer after the kill')
            R.check(flag == 0, 'global RPC-wait flag back to 0')
            slots, _, free = R.rtx_state(emu, table, pool)
            R.check(slots[11] == 0 and free == base_free, 'TCB released')
            R.dismiss(emu)
        print('-- file service after the kills (XFIO)')
        fs = T.nm(a.out / 'xfio' / 'xfio.elf')
        R.launch(emu, 'XFIO', 3.0, first=False)
        time.sleep(6.0)
        ok, err, bad = emu.word(fs['fio_ok']), emu.word(fs['fio_err']), emu.word(fs['fio_mismatch'])
        print(f'     XFIO ok {ok} err {err} bad {bad}')
        R.check(ok > 0 and err == 0 and bad == 0, 'stock file service healthy after the kills')
    finally:
        q.terminate(); q.wait(timeout=10)
    nf = sum(1 for ok, _ in R.results if not ok)
    print(f'{len(R.results) - nf}/{len(R.results)} PASS' + (f', {nf} FAIL' if nf else ''))


if __name__ == '__main__':
    main()
