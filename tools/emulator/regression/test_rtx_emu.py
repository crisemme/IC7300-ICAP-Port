#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
r"""M2 A6: emulator test of the RTX app task (12th slot, loader M2 A5). QEMU only.

Card: \homebrew\HELLO, SKIM, TICK, WORK (.BIN). Picker rows: 0 HELLO, 1 SKIM, 2 TICK, 3 WORK.
Checks guest memory through QMP (xp) and, for "which RTX task is running", through the QEMU
gdbstub (hardware breakpoint + os_tsk.run). This validates the RTX task model, not the
borrowed-list window (window texts are read from runtime buffers only as a progress signal).

Phases (selected with --phase, default all):
  boot    11 stock tasks in slots 1..11 with stock priorities, slot 12 free, kernel literal
          points at the loader table, pool free list intact; UI responds; PCM queue moves.
  tick    TICK in slot 12 (id 12, prio 1, stack in the app heap); its code runs as task 12 and
          the loader idle hook as a different (stock UI) task; counter advances; STOP -> normal
          return; TCB and stack released.
  work    WORK (CPU-bound, ignores STOP) at prio 1: progress, UI still serves STOP; forced kill
          after 3 s; counter frozen afterwards; TCB and stack released.
  cycles  --cycles N TICK start/STOP cycles (+ --work-cycles M WORK kills): no growth.
Usage: test_rtx_emu.py --out the local v1.0 build --loader-elf .../loader.elf [--phase ..]
"""
import e3_config as E3
import argparse, re, struct, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_icap_emu as I  # noqa: E402
T = I.T

OS_TSK = 0x20390a70                  # RTX os_tsk {run, new} (literal at 0x20005954, SVC exit)
LIT_TABLE = 0x20188344               # kernel literal -> os_active_TCB (patched by the loader)
MAXTASKRUN = 0x2033602c
STOCK_PRIO = [6, 7, 6, 3, 2, 5, 4, 4, 4, 4, 5]


def prio_ok(prios):
    # stock task 3 (graphics worker) is moved between raw 6 and raw 1 by the UI task (~100 Hz,
    # 0x2007f0a8, stock behaviour): accept both values for it, exact match for the others
    return len(prios) == 11 and all(p == q or (i == 2 and p in (1, 6)) for i, (p, q) in enumerate(zip(prios, STOCK_PRIO)))
PCM_WRITER = 0x203fc000              # SSIF0 RX PCM queue writer (0x203fbdc0 + 0x240)
ROW = {"HELLO": 0, "SKIM": 1, "TICK": 2, "WORK": 3, "XFIO": 4, "XKIO": 5}
GDB_TIMEOUT = 30
results = []


def check(cond, what):
    results.append((bool(cond), what))
    print(('PASS ' if cond else 'FAIL ') + what, flush=True)
    return cond


def tcb_info(emu, tcb):
    b = emu.read(tcb, 48)
    return {'state': b[1], 'prio': b[2], 'id': b[3], 'stk_size': struct.unpack_from('<H', b, 38)[0],
            'stack': struct.unpack_from('<I', b, 44)[0]}


def rtx_state(emu, table, pool):
    slots = [emu.word(table + 4 * i) for i in range(12)]
    hdr = struct.unpack('<3I', emu.read(pool, 12))
    free, p, seen = 0, hdr[0], set()
    while p and p not in seen and free < 64:
        seen.add(p); free += 1; p = emu.word(p)
    return slots, hdr, free


def gdb_run_task(bp):
    """Stop at hardware breakpoint bp, return (os_tsk.run, its task id); target resumes after."""
    cmds = ('set pagination off\nset confirm off\nset architecture armv7\ntarget remote 127.0.0.1:1234\n'
            f'hbreak *{bp & ~1:#x}\ncontinue\nx/1wx {OS_TSK:#x}\n'
            f'python\nimport gdb\nr=int.from_bytes(gdb.selected_inferior().read_memory({OS_TSK:#x},4).tobytes(),"little")\n'
            'print("@@RUN", hex(r), gdb.selected_inferior().read_memory(r+3,1).tobytes()[0])\nend\n'
            'delete\ndetach\n')
    Path('./rtx_gdb.cmd').write_text(cmds)
    try:
        out = subprocess.run(['gdb-multiarch', '-nx', '-batch', '-x', './rtx_gdb.cmd'],
                             capture_output=True, text=True, timeout=GDB_TIMEOUT).stdout
    except subprocess.TimeoutExpired:
        return None, None
    m = re.search(r'@@RUN (0x[0-9a-f]+) (\d+)', out)
    return (int(m.group(1), 16), int(m.group(2))) if m else (None, None)


def dismiss(emu):
    for _ in range(2):
        emu.press('EXIT', 1.5)


def launch(emu, name, settle=3.0, first=False):
    I.goto_apps(emu, first=first)
    labels = [l.decode() for l in I.labels_now(emu)]
    I.tap_row(emu, labels.index(name) if name in labels else ROW[name], settle)


def phase_boot(emu, a, table, pool, api):
    print('-- boot (no apps)')
    check(emu.word(LIT_TABLE) == table, f'kernel literal -> loader os_active_TCB {table:#x}')
    check(struct.unpack('<H', emu.read(MAXTASKRUN, 2))[0] == 12, 'os_maxtaskrun = 12')
    slots, hdr, free = rtx_state(emu, table, pool)
    infos = [tcb_info(emu, t) for t in slots[:11] if t]
    check(len(infos) == 11 and all(pool < t < pool + 12 + 52 * 12 for t in slots[:11]),
          '11 stock TCBs, all inside the new pool')
    check([i['id'] for i in infos] == list(range(1, 12)), 'stock task ids 1..11')
    print('     stock prio now:', [i['prio'] for i in infos], 'state:', [i['state'] for i in infos])
    check(prio_ok([i['prio'] for i in infos]), f'stock priorities unchanged {STOCK_PRIO} (task 3: 6 or 1)')
    check(slots[11] == 0, 'slot 12 free')
    check(free == 1, f'pool free list: exactly 1 free TCB block ({free})')
    check(emu.word(api + I.API_IDLE) == 0, 'no app resident')
    w1 = emu.word(PCM_WRITER); time.sleep(1.0); w2 = emu.word(PCM_WRITER)
    check(w1 != w2, f'stock PCM queue writer moves ({w1:#x} -> {w2:#x})')
    I.goto_apps(emu, first=True)
    emu.shot('rtx-0-picker')
    check({b'HELLO', b'SKIM', b'TICK', b'WORK', b'XFIO', b'XKIO'} <= set(I.labels_now(emu)), 'UI: picker lists the apps')
    emu.press('EXIT', 1.5)
    return hdr, free


def phase_tick(emu, a, table, pool, api, base_free):
    print('-- TICK (normal termination)')
    sym = T.nm(a.out / 'tick' / 'tick.elf')
    launch(emu, 'TICK')
    slots, _, free = rtx_state(emu, table, pool)
    t12 = slots[11]
    check(t12 != 0, f'TICK task in slot 12 (TCB {t12:#x})')
    if not t12:
        return
    inf = tcb_info(emu, t12)
    print('     slot 12:', inf)
    check(inf['id'] == 12 and inf['prio'] == 1, 'task id 12, raw priority 1')
    sl, sh = emu.word(sym['stack_lo']), emu.word(sym['stack_hi'])
    check(sl <= inf['stack'] < sh or inf['stack'] == sl, f'TCB stack {inf["stack"]:#x} is the runtime stack [{sl:#x},{sh:#x})')
    check(emu.word(sym['tid']) == 12, 'runtime tid = 12')
    run, rid = gdb_run_task(sym['icc_set_line'])
    check(run == t12 and rid == 12, f'icap_set_line() executes as RTX task 12 (os_tsk.run {run})')
    run2, rid2 = gdb_run_task(T.nm(a.loader_elf)['hb_idle_hook'])
    check(run2 not in (None, t12) and rid2 in range(1, 12),
          f'loader idle hook executes on stock task {rid2} (UI thread), not on the app task')
    l1 = I.labels_now(emu)[0]; time.sleep(2.0); l2 = I.labels_now(emu)[0]
    check(l1 != l2 and l2.startswith(b'tick '), f'counter advances ({l1!r} -> {l2!r})')
    emu.shot('rtx-tick-before-stop')
    print('     before STOP: title', I.title_now(emu), 'rows', I.labels_now(emu))
    I.tap_row(emu, 8, 3.0)                                    # STOP
    emu.shot('rtx-tick-after-stop')
    check(emu.word(api + I.API_IDLE) == 0, 'STOP: app ended')
    check(emu.word(sym['task_done']) == 1, 'normal return from app_main (task_done)')
    check(struct.unpack('<i', emu.read(sym['icc_diag'] + 40, 4))[0] == 0, 'no runtime error')
    slots, _, free = rtx_state(emu, table, pool)
    check(slots[11] == 0 and free == base_free, f'TCB released (slot 12 free, {free} free blocks)')
    check(emu.word(sym['stack_lo']) == 0 and emu.word(sym['tid']) == 0, 'stack released, tid cleared')
    print('     stack used:', emu.word(sym['icc_diag'] + 0) if 'icc_diag' in sym else '?')
    emu.press('EXIT', 2.0)


def phase_work(emu, a, table, pool, api, base_free):
    print('-- WORK (CPU-bound, forced termination)')
    sym = T.nm(a.out / 'work' / 'work.elf')
    launch(emu, 'WORK')
    slots, _, _ = rtx_state(emu, table, pool)
    t12 = slots[11]
    check(t12 != 0 and tcb_info(emu, t12)['prio'] == 1, 'WORK in slot 12 at raw priority 1')
    c1 = emu.word(sym['work_count']); time.sleep(2.0); c2 = emu.word(sym['work_count'])
    check(c2 > c1, f'no starvation: work_count {c1} -> {c2} in 2 s')
    samples = [emu.word(OS_TSK) for _ in range(40)]
    share = sum(1 for s in samples if s == t12) / len(samples)
    print(f'     os_tsk.run == app in {share:.0%} of 40 monitor samples')
    t0 = time.time()
    I.tap_row(emu, 8, 0.5)                                    # STOP (ignored by WORK)
    check(emu.read(sym['icc_stopping'], 1)[0] == 1 if 'icc_stopping' in sym else True,
          'UI thread served the STOP tap while WORK hogs the CPU')
    while emu.word(table + 44) and time.time() - t0 < 10:
        time.sleep(0.25)
    dt = time.time() - t0
    check(emu.word(table + 44) == 0 and 2.5 <= dt <= 6.5, f'forced kill: slot 12 released {dt:.1f} s after the ignored STOP')
    print('     popup:', emu.cstr(sym['popup_req']) if 'popup_req' in sym else '?')
    emu.shot('rtx-work-after-kill')
    dismiss(emu)
    time.sleep(1.0)
    check(emu.word(api + I.API_IDLE) == 0, 'app unloaded after the kill')
    c3 = emu.word(sym['work_count']); time.sleep(1.0); c4 = emu.word(sym['work_count'])
    check(c3 == c4, 'killed task does not run any more')
    slots, _, free = rtx_state(emu, table, pool)
    check(slots[11] == 0 and free == base_free, f'TCB released after kill ({free} free blocks)')
    check(emu.word(sym['stack_lo']) == 0 and emu.word(sym['tid']) == 0, 'stack released after kill')
    check(struct.unpack('<i', emu.read(sym['icc_diag'] + 40, 4))[0] != 0, 'kill reported as runtime error')
    emu.shot('rtx-work-killed')


def phase_fio(emu, a, table, pool, api, base_free):
    print('-- XFIO (file service from the RTX app task)')
    sym = T.nm(a.out / 'xfio' / 'xfio.elf')
    launch(emu, 'XFIO', 3.0)
    check(rtx_state(emu, table, pool)[0][11] != 0, 'XFIO in slot 12')
    time.sleep(10.0)
    g = lambda n: emu.word(sym[n])
    r, ok, err, bad = g('fio_rounds'), g('fio_ok'), g('fio_err'), g('fio_mismatch')
    print(f'     rounds {r}, verified reads {ok}, errors {err} (last rc {struct.unpack("<i", emu.read(sym["fio_last_rc"], 4))[0]}), mismatches {bad}')
    check(ok > 0 and err == 0 and bad == 0, 'write + 4 verified reads per round from task 12, no error')
    I.tap_row(emu, 8, 4.0)
    check(emu.word(api + I.API_IDLE) == 0 and emu.word(sym['task_done']) == 1, 'XFIO stopped normally')
    slots, _, free = rtx_state(emu, table, pool)
    check(slots[11] == 0 and free == base_free, 'TCB released')
    emu.press('EXIT', 1.5)


def phase_cycles(emu, a, table, pool, api, base_hdr, base_free):
    print(f'-- {a.cycles} TICK cycles + {a.work_cycles} WORK kills')
    sym = T.nm(a.out / 'tick' / 'tick.elf')
    bad = 0
    for n in range(a.cycles):
        launch(emu, 'TICK')
        ok = rtx_state(emu, table, pool)[0][11] != 0
        time.sleep(0.5)
        I.tap_row(emu, 8, 2.5)
        slots, hdr, free = rtx_state(emu, table, pool)
        ok = ok and slots[11] == 0 and free == base_free and hdr == base_hdr and emu.word(sym['stack_lo']) == 0 \
            and emu.word(api + I.API_IDLE) == 0
        bad += not ok
        print(f'     cycle {n + 1}: {"ok" if ok else "BAD"} free={free} hdr0={hdr[0]:#x}', flush=True)
        emu.press('EXIT', 1.5)
    check(bad == 0, f'{a.cycles} TICK cycles without leaks')
    wsym = T.nm(a.out / 'work' / 'work.elf')
    for n in range(a.work_cycles):
        launch(emu, 'WORK')
        time.sleep(0.5)
        I.tap_row(emu, 8, 0.5)
        t0 = time.time()
        while emu.word(api + I.API_IDLE) and time.time() - t0 < 10:
            time.sleep(0.5)
        slots, hdr, free = rtx_state(emu, table, pool)
        ok = slots[11] == 0 and free == base_free and emu.word(wsym['stack_lo']) == 0
        bad += not ok
        print(f'     kill {n + 1}: {"ok" if ok else "BAD"} free={free}', flush=True)
        dismiss(emu)
    check(bad == 0, f'{a.work_cycles} forced kills without leaks')
    slots, hdr, free = rtx_state(emu, table, pool)
    check(prio_ok([tcb_info(emu, t)['prio'] for t in slots[:11]]), 'stock tasks intact after cycles')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(E3.BUILD))
    ap.add_argument('--loader-elf', type=Path, default=Path(E3.LOADER_ELF))
    ap.add_argument('--phase', default='boot,tick,work,cycles')
    ap.add_argument('--cycles', type=int, default=20)
    ap.add_argument('--work-cycles', type=int, default=3)
    ap.add_argument('--boot-wait', type=float, default=35.0)
    a = ap.parse_args()
    a.picker_open = False
    shots = a.out / 'shots-rtx'; shots.mkdir(exist_ok=True)
    ls = T.nm(a.loader_elf)
    api, table, pool = ls['g_api'], ls['hb_rtx_active_tcb'], ls['hb_rtx_tcb_pool']
    for p in (T.QMP, T.FPS):
        Path(p).unlink(missing_ok=True)
    D = a.out / 'emu'
    proc = subprocess.Popen([str(T.QEMU), '-M', 'rz-a1h', '-display', 'none', '-monitor', 'none',
        '-serial', 'none', '-kernel', str(D / 'flash.bin'),
        '-global', f"rza1h-riic.image={E3.EEPROM}",
        '-qmp', f'unix:{T.QMP},server,nowait',
        '-chardev', f'socket,id=fpctl,path={T.FPS},server=on,wait=off',
        '-drive', f"if=sd,format=raw,file={D / 'sdcard.img'}", '-gdb', 'tcp:127.0.0.1:1234'],
        stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(a.boot_wait)
        emu = T.Emu(shots)
        phases = a.phase.split(',')
        base_hdr, base_free = phase_boot(emu, a, table, pool, api)
        if 'tick' in phases:
            phase_tick(emu, a, table, pool, api, base_free)
        if 'work' in phases:
            phase_work(emu, a, table, pool, api, base_free)
        if 'fio' in phases:
            phase_fio(emu, a, table, pool, api, base_free)
        if 'cycles' in phases:
            phase_cycles(emu, a, table, pool, api, base_hdr, base_free)
    finally:
        proc.terminate(); proc.wait(timeout=10)
    nf = sum(1 for ok, _ in results if not ok)
    print(f'{len(results) - nf}/{len(results)} PASS' + (f', {nf} FAIL' if nf else ''))
    sys.exit(1 if nf else 0)


if __name__ == '__main__':
    main()
