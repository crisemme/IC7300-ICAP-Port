#!/usr/bin/env python3
# SPDX-License-Identifier: MIT; Copyright (c) 2026 IZ0IEN.
"""Build any ICAP app from its unchanged sources for the IC-7300 homebrew loader (ABI v5).

Usage:  build_icap_app.py <manifest.json> [--out DIR]

The manifest names the app's upstream sources and its build settings; nothing app-specific
lives in the runtime. Fields (paths relative to the manifest unless absolute):
  name            8.3 stem of the .BIN on the SD card, e.g. "SKIM"
  title           window title (the ICAP packer's --name)
  directory       app folder on the SD card, e.g. "C:\\homebrew\\SKIM"
  background      true = EXIT hides the window, the app keeps running (packer --background)
  decoder_mode    registered decoder mode name or null (packer --mode NAME[:keep])
  decoder_title   optional native DECODE title while the decoder owns it (printable ASCII,
                  1-11 chars: the 1.42 title renderer shows 11; the v3 slot holds 29; per mode: "title" in decoder_modes entries). Absent: the loader
                  shows "<MODE> DECODE". Any title makes the trailer v3 (MD5 loader).
  fpu             optional "vfpv3-d16": app sources built softfp with hardware VFP
  (credit         removed in MD5: the native DECODE buffer holds decoded text only)
  keep_radio_mode true for ":keep" modes
  stack           app stack bytes (packer --stack)
  sources         the app's own C sources (upstream, unmodified)
  defines         extra -D flags (build configuration only)
  include         extra include directories
Output: <out>/<NAME>.BIN plus build.json (sizes, entry, hashes of every input and output).
"""
import argparse, hashlib, json, pathlib, re, shutil, struct, subprocess, sys, zlib

HERE = pathlib.Path(__file__).resolve().parent            # applications/icap_compat
SDK = pathlib.Path(__import__("os").environ.get("ICAP_SDK", str(HERE.parent / "homebrew" / "sdk")))
ABI = 6                                                     # hb/abi.h HB_ABI_VERSION (v6: launch_mode)
REGION, REGION_END = 0x20610000, 0x20710000

COMPAT = ['compat.c', 'task.c', 'stock142.c', 'files.c', 'audio.c', 'ui_native.c', 'sqrt_soft.c', 'icap_main.c']
RUNTIME = ['crt0.S', 'runtime.c', 'audio.c', 'heap.c', 'math.c', 'libc.c', 'ui_dialog.c',
           'gfx.c', 'font.c', 'input.c']


def c_str(s):
    return '0' if s is None else '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def run(argv):
    argv = list(map(str, argv))
    r = subprocess.run(argv, capture_output=True, text=True, timeout=120)
    if r.returncode:
        sys.stderr.write(' '.join(argv) + '\n' + r.stdout + r.stderr)
        raise SystemExit(f'build failed ({r.returncode})')
    return r.stdout


META_MAGIC, META_VERSION, META_LEN = 0x314d4248, 2, 64          # sdk/include/hb/appmeta.h
META_VERSION_V3, EXT_LEN, TITLE_MAX = 3, 128, 29                 # v3: hb_app_ext before the trailer
TITLE_SHOWN = 11     # the stock 1.42 DECODE title renderer shows at most 11 chars (QEMU, MD5 tests)
META_BACKGROUND = 4
RMODE = {'keep': 0, 'usbd': 1}                                   # ICAP_RMODE_KEEP / ICAP_RMODE_USBD
RF = {'LSB': 0, 'USB': 1, 'CW': 2, 'CW-R': 3, 'RTTY': 4, 'RTTY-R': 5, 'AM': 6, 'FM': 7,   # hb/appmeta.h
      'LSB-D': 8, 'USB-D': 9, 'AM-D': 14, 'FM-D': 15}
RF_NONE = 0xff


def manifest_modes(m):
    """Decoder modes from the manifest, as the ICAP packer's --mode NAME[:usbd|keep] (up to 4,
    name up to 4 chars). Either 'decoder_modes': [{'name', 'radio_mode'}] or the single
    'decoder_mode' + 'keep_radio_mode' pair. One table feeds both the runtime options and the BIN
    metadata trailer, so what the loader registers is what the app reports with icap_mode()."""
    if 'decoder_modes' in m:
        assert not m.get('decoder_mode') and not m.get('keep_radio_mode'), 'decoder_modes and decoder_mode both set'
        assert 'decoder_title' not in m, 'decoder_title with decoder_modes: use "title" per mode'
        modes = [dict(name=x['name'], radio_mode=x.get('radio_mode', 'usbd'), title=x.get('title'),
                      rf_compat=x.get('rf_compat'), rf_activate=x.get('rf_activate')) for x in m['decoder_modes']]
    elif m.get('decoder_mode'):
        modes = [dict(name=m['decoder_mode'], radio_mode='keep' if m.get('keep_radio_mode') else 'usbd',
                      title=m.get('decoder_title'),
                      rf_compat=m.get('rf_compat'), rf_activate=m.get('rf_activate'))]
    else:
        assert not m.get('keep_radio_mode'), 'keep_radio_mode without decoder_mode'
        assert 'decoder_title' not in m, 'decoder_title without decoder_mode'
        modes = []
    assert len(modes) <= 4, 'at most 4 decoder modes (ICAP)'
    for x in modes:
        assert re.fullmatch(r'[A-Z0-9_-]{1,4}', x['name']), f"mode name {x['name']!r}: 1-4 chars of A-Z 0-9 _ -"
        assert x['radio_mode'] in RMODE, f"radio_mode {x['radio_mode']!r}: keep or usbd"
        t = x.get('title')
        assert t is None or (isinstance(t, str) and 1 <= len(t) <= TITLE_MAX and
                             all(0x20 <= ord(c) <= 0x7e for c in t)), \
            f"decoder title {t!r}: 1-{TITLE_MAX} printable ASCII chars"
        assert t is None or len(t) <= TITLE_SHOWN, \
            f"decoder title {t!r}: the IC-7300 1.42 DECODE title shows at most {TITLE_SHOWN} chars (no truncation allowed)"
        compat = x['rf_compat'] or []
        assert all(c in RF for c in compat), f"rf_compat {compat}: names from {sorted(RF)}"
        act = x['rf_activate']
        assert act is None or act in compat, f"rf_activate {act!r} must be one of rf_compat"
        if x['radio_mode'] == 'usbd':   # original ICAP semantics: USB-D, stays only in USB-D
            assert set(compat) <= {'USB-D'} and act in (None, 'USB-D'), 'usbd modes are USB-D only'
            compat, act = ['USB-D'], 'USB-D'
        elif not compat:
            print(f"note: KEEP mode {x['name']} has no rf_compat: Apps menu only, not in the MODE cycle")
        x['rf_compat_bits'] = sum(1 << RF[c] for c in compat)
        x['rf_activate_idx'] = RF[act] if act else RF_NONE
    assert len({x['name'] for x in modes}) == len(modes), 'duplicate mode name'
    return modes


def append_meta(binary, data, m, modes, syms, image_end):
    """Append the 64-byte hb_app_meta trailer generated from the manifest (decoder_mode,
    keep_radio_mode, background, title). Upstream sources are not involved. The trailer is loaded
    with the file into the app's .bss (zeroed by crt0), so check it lies past the stored image
    (__hb_load_end), inside __bss_start.. and below image_end."""
    sym = {l.split()[2]: int(l.split()[0], 16) for l in syms.splitlines() if len(l.split()) == 3}
    load_end = sym['__hb_load_end']
    assert REGION + len(data) == load_end, ('stored image != __hb_load_end', hex(REGION + len(data)), hex(load_end))
    assert sym['__bss_start'] >= load_end
    flags = META_BACKGROUND if m.get('background') else 0
    titles = [md.get('title') or '' for md in modes] + [''] * (4 - len(modes))
    ext = b''
    if any(titles):                     # v3: hb_app_ext (titles, reserved, crc32) before the trailer
        body = b''.join(t.encode('ascii').ljust(TITLE_MAX + 1, b'\0') for t in titles) + b'\0' * 4
        ext = body + struct.pack('<I', zlib.crc32(body) & 0xffffffff)
        assert len(ext) == EXT_LEN
    assert REGION + len(data) + len(ext) + META_LEN <= image_end, 'image_end does not cover the metadata tail'
    table = b''.join(struct.pack('<6sBB', md['name'].encode(), RMODE[md['radio_mode']], 0) for md in modes)
    table = table.ljust(32, b'\0')
    compat = [md['rf_compat_bits'] for md in modes] + [0] * (4 - len(modes))
    act = [md['rf_activate_idx'] for md in modes] + [0] * (4 - len(modes))
    head = struct.pack('<IHHI32sI4H4B', META_MAGIC, META_VERSION_V3 if ext else META_VERSION, META_LEN,
                       flags, table, len(data), *compat, *act)
    meta = head + struct.pack('<I', zlib.crc32(head) & 0xffffffff)
    assert len(meta) == META_LEN
    out = data + ext + meta
    binary.write_bytes(out)
    return out


def vfp_check(elf, fpu_objects):
    """Soft apps: no VFP/NEON at all. fpu apps: VFP only inside functions defined by the app's own
    (fpu) objects -- never in the runtime/SDK code that also runs on firmware threads or in the
    tick ISR --, no Advanced SIMD (NEON) and no d16-d31 / q registers."""
    allowed = set()
    for o in fpu_objects:
        for l in run(['arm-none-eabi-nm', '--defined-only', o]).splitlines():
            parts = l.split()
            if len(parts) == 3 and parts[1] in 'tT':
                allowed.add(parts[2])
    func, bad = None, []
    for l in run(['arm-none-eabi-objdump', '-d', '--no-show-raw-insn', elf]).splitlines():
        h = re.match(r'^[0-9a-f]+ <([^>]+)>:', l)
        if h:
            func = h.group(1)
            continue
        if '\t' not in l:
            continue
        ins = l.split('\t', 1)[1].strip()
        if not re.match(r'(v[a-z]|f(ld|st|mx|mrx|mxr))', ins):
            continue
        neon = bool(re.search(r'\bq\d+\b|\bd(1[6-9]|2\d|3[01])\b|\.(i8|i16|i32|i64|s8|u8|s16|u16|p8)\b|vld[1-4]|vst[1-4]', ins))
        if neon or func not in allowed:
            bad.append(f'{func}: {ins}')
    assert not bad, 'VFP/NEON outside the fpu sources or not VFPv3-D16: ' + bad[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('manifest')
    ap.add_argument('--out')
    a = ap.parse_args()
    mpath = pathlib.Path(a.manifest).resolve()
    m = json.loads(mpath.read_text())
    if 'credit' in m:
        sys.exit(f"{mpath}: the 'credit' key is unsupported (it injected text into the native "
                 "DECODE buffer). Use 'decoder_title' for the DECODE window title and keep "
                 "attribution in the manifest notes, sources and documentation.")
    modes = manifest_modes(m)
    base = mpath.parent
    rel = lambda p: (pathlib.Path(p) if pathlib.Path(p).is_absolute() else base / p).resolve()
    out = pathlib.Path(a.out).resolve() if a.out else base / 'build-7300'
    out.mkdir(parents=True, exist_ok=True)
    name = m['name'].upper()
    assert 1 <= len(name) <= 8 and name.isalnum(), 'name must be an 8.3 stem'

    opts = out / 'icap_app_options.c'
    opts.write_text(
        '/* generated by build_icap_app.py from %s */\n#include "icap_compat.h"\n'
        'static const struct icap_compat_mode icap_app_modes[4]={%s};\n'
        'const struct icap_compat_options icap_app_options={\n'
        '  .name=%s,.app_directory=%s,.background=%s,\n'
        '  .decoder_mode=%s,.keep_radio_mode=%s,.stack_bytes=%d,.demo=false,\n'
        '  .modes=icap_app_modes,.mode_count=%d};\n' % (
            mpath.name, ','.join('{"%s",%d}' % (x['name'], RMODE[x['radio_mode']]) for x in modes) or '{"",0}',
            c_str(m['title']), c_str(m['directory']),
            'true' if m.get('background') else 'false', c_str(modes[0]['name'] if modes else None),
            'true' if modes and modes[0]['radio_mode'] == 'keep' else 'false', int(m.get('stack', 16384)),
            len(modes)))

    flags = ['-mcpu=cortex-a9', '-marm', '-mfloat-abi=soft', '-std=c11', '-O2', '-ffreestanding',
             '-fno-builtin', '-fno-math-errno', '-fno-pic', '-nostdlib', '-ffunction-sections',
             '-fdata-sections', '-fno-common', '-Wall', '-Wextra', '-DICAP_HOMEBREW',
             *['-D' + d for d in m.get('defines', [])],
             '-I' + str(HERE / 'upstream-sdk'), '-I' + str(HERE / 'include'), '-I' + str(HERE / 'src'),
             '-I' + str(HERE / 'audio'), '-I' + str(SDK / 'include'),
             *['-I' + str(rel(i)) for i in m.get('include', [])]]
    sources = [rel(s) for s in m['sources']]
    # Opt-in hardware floating point for the app's own sources ("fpu": "vfpv3-d16"). The ABI
    # stays soft (softfp passes floats in core registers), so the runtime, SDK and libgcc remain
    # soft-float and link unchanged. Only VFPv3-D16 is allowed: the stock RTX enables VFP per task
    # lazily (Undefined-instruction trap 0x200050cc -> 0x200b9638 -> 0x20005458, coprocessors
    # 10/11 only) and its context switch (0x200057e8/0x20005854) saves/restores FPSCR + d0-d15
    # only, flagged in TCB+37 bit 1 (cleared at task creation, rt_init_context 0x201876d2).
    # NEON or d16-d31 would be neither trapped nor preserved. See docs/CHECKPOINT_ICAP_FPU_SUPPORT.md.
    fpu = m.get('fpu')
    assert fpu in (None, 'vfpv3-d16'), 'fpu: only "vfpv3-d16" is supported (stock RTX saves d0-d15)'
    fpu_flags = [f for f in flags if f != '-mfloat-abi=soft'] + ['-mfloat-abi=softfp', '-mfpu=vfpv3-d16']
    patched = []
    for pt in m.get('patches', []):
        # Documented local patches to upstream app sources (e.g. apps/skim/*.patch). The upstream
        # tree is never touched: the files under 'root' that the build uses are copied to
        # <out>/patched (keeping their relative layout for "../src/x.h" includes) and patched there.
        root = rel(pt['root'])
        dst = out / 'patched'
        if dst.exists():
            shutil.rmtree(dst)
        for f in [x for x in root.rglob('*') if x.is_file() and x.suffix in ('.c', '.h')]:
            t = dst / f.relative_to(root)
            t.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, t)
        pfile = rel(pt['file'])
        run(['patch', '-p1', '--forward', '--batch', '-d', str(dst), '-i', str(pfile)])
        sources = [dst / pathlib.Path(x).resolve().relative_to(root) if str(pathlib.Path(x).resolve()).startswith(str(root) + '/') else x
                   for x in sources]
        patched.append(dict(file=str(pfile), sha256=hashlib.sha256(pfile.read_bytes()).hexdigest()))
    app_sources = set(map(str, sources))
    sources += [HERE / 'src' / s for s in COMPAT] + [HERE / 'audio/resample.c', opts]
    sources += [SDK / 'runtime' / s for s in RUNTIME]
    objects, fpu_objects = [], []
    for i, src in enumerate(sources):
        obj = out / f'{i:02}_{src.stem}.o'
        use_fpu = bool(fpu) and str(src) in app_sources
        run(['arm-none-eabi-gcc', *(fpu_flags if use_fpu else flags), '-c', src, '-o', obj])
        if use_fpu:
            fpu_objects.append(obj)
        if src.parent.name == 'runtime' and src.name == 'libc.c':
            # an app may bring its own freestanding memcpy/memset (SKIM does): ours yield
            run(['arm-none-eabi-objcopy', '--weaken', obj])
        objects.append(obj)
    elf, binary = out / f'{name.lower()}.elf', out / f'{name}.BIN'
    stack = int(m.get('stack', 16384))       # app task stack (heap); the UI coroutine keeps 8 KB
    run(['arm-none-eabi-gcc', *flags, '-T', HERE / 'app_icap.ld', '-Wl,--defsym=__hb_stack_size=8192',
         '-Wl,--gc-sections', '-Wl,--no-warn-rwx-segments', '-Wl,-Map,' + str(out / f'{name.lower()}.map'),
         *objects, '-lgcc', '-o', elf])
    undef = run(['arm-none-eabi-nm', '-u', elf]).strip()
    assert not undef, 'unresolved symbols: ' + undef
    vfp_check(elf, fpu_objects)
    run(['arm-none-eabi-objcopy', '-O', 'binary', elf, binary])
    data = binary.read_bytes()
    magic, abi, entry, end = struct.unpack_from('<4I', data)
    assert magic == 0x31304248 and abi == ABI and entry % 4 == 0, (hex(magic), abi, hex(entry))
    assert REGION <= entry < REGION + len(data) and end <= REGION_END
    syms = run(['arm-none-eabi-nm', elf])
    assert ' T app_main' in syms, 'the app must provide app_main(svc)'
    data = append_meta(binary, data, m, modes, syms, end)
    result = dict(name=name, title=m['title'], binary=str(binary), size=len(data), abi=abi,
                  entry=hex(entry), image_end=hex(end), ram_bytes=end - REGION, stack_bytes=stack,
                  decoder_modes=modes, background=bool(m.get('background')), patches=patched,
                  fpu=fpu,
                  sha256=hashlib.sha256(data).hexdigest(),
                  inputs_sha256={str(p): hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
                                 for p in sorted(set(map(str, sources + [HERE / 'app_icap.ld', mpath])))})
    (out / 'build.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'inputs_sha256'}, indent=1))


if __name__ == '__main__':
    main()
