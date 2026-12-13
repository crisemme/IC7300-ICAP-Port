# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Verifiche statiche del checkpoint 0; legge soltanto input e due estrazioni.

Passare il DAT stock e le due directory prodotte dall'estrattore upstream.
Non importa codice dai riferimenti, non comprime e non modifica binari.
"""

import argparse
import hashlib
import json
from pathlib import Path
import struct

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('stock_dat', type=Path)
parser.add_argument('first_extraction', type=Path)
parser.add_argument('second_extraction', type=Path)
args = parser.parse_args()
source = args.stock_dat
runs = [args.first_extraction, args.second_extraction]
expected_files = {'body.bin', 'chunk1_font1.ttf', 'chunk2_font2.ttf',
                  'chunk3.bin', 'chunk4.bin', 'chunk5_tail.bin', 'manifest.json'}
data = source.read_bytes()
assert hashlib.md5(data).hexdigest() == 'ea3684aab258ad2fe72318f71e0a1977'
print('DAT', len(data), 'SHA256', hashlib.sha256(data).hexdigest())
for run in runs:
    assert {p.name for p in run.iterdir()} == expected_files
    manifest = json.loads((run / 'manifest.json').read_text())
    assert manifest['source'] == str(source)
    assert manifest['total_size'] == len(data) == manifest['accounted_bytes']
    assert manifest['unaccounted_bytes'] == 0
    assert manifest['warnings'] == []
    assert manifest['body_length'] == 3738392
    components = manifest['components']
    for key, name in [('body', 'body.bin'), ('chunk1_font1', 'chunk1_font1.ttf'),
                      ('chunk2_font2', 'chunk2_font2.ttf'), ('chunk3', 'chunk3.bin'),
                      ('chunk4', 'chunk4.bin'), ('chunk5_tail', 'chunk5_tail.bin')]:
        info = components[key]
        payload = (run / name).read_bytes()
        if 'decompressed_size' in info:
            assert len(payload) == info['decompressed_size']
            assert 0 <= info['offset'] < info['offset'] + info['compressed_size'] <= len(data)
        else:
            assert len(payload) == info['size']
            assert struct.unpack_from('<I', data, info['offset'])[0] == len(payload)
            assert payload == data[info['offset'] + 4:info['offset'] + 4 + len(payload)]
    body = (run / 'body.bin').read_bytes()
    assert len(body) == 3738392
    assert hashlib.md5(body).hexdigest() == '567155a510c46242bf919b39c2797005'
    assert struct.unpack_from('<I', data, 0x1002c)[0] == len(body)
    assert components['body']['offset'] == 0x10030
    assert components['body']['offset'] + components['body']['compressed_size'] <= components['chunk1_font1']['offset']
    for left, right in [('chunk1_font1', 'chunk2_font2'), ('chunk2_font2', 'chunk3')]:
        assert components[left]['offset'] + 4 + components[left]['size'] <= components[right]['offset']
    assert components['chunk3']['offset'] + 4 + components['chunk3']['size'] == components['chunk4']['offset']
    assert components['chunk4']['offset'] + components['chunk4']['compressed_size'] == components['chunk5_tail']['offset']
    assert components['chunk5_tail']['offset'] + components['chunk5_tail']['compressed_size'] == len(data)
    print('PASS manifest, dimensioni, confini, font/chunk3 e MD5 body:', run.name)
    for name in sorted(expected_files):
        payload = (run / name).read_bytes()
        print(run.name, name, 'bytes', len(payload), 'SHA256', hashlib.sha256(payload).hexdigest())

for name in sorted(expected_files):
    assert (runs[0] / name).read_bytes() == (runs[1] / name).read_bytes(), name
print('PASS: due processi separati, tutti i 7 file identici byte per byte, manifest incluso')

# Checksum interno descritto in container.py: controllo in sola lettura,
# indipendente dal parser; non confonderlo con MD5 dell'intero DAT.
size1 = struct.unpack_from('<I', data, 0x10)[0]
digest_offset = 0x2c + size1
stored = data[digest_offset:digest_offset + 16]
computed = hashlib.md5(data[0x2c:digest_offset]).digest()
print(f'Checksum interno: regione [0x2c,{digest_offset:#x}), campo {digest_offset:#x}',
      'stored', stored.hex(), 'computed', computed.hex())
assert stored == computed
print('PASS: checksum interno; chunk4 legacy inizia sul campo checksum, interpretazione non semantica')

# Decodifica manuale degli otto vettori A32 e dei relativi literal LE.
# PC in A32 = indirizzo istruzione + 8. La base è quella documentata,
# corroborata dalla corrispondenza tra literal e offset interni al body.
base = 0x20005000
body = (runs[0] / 'body.bin').read_bytes()
for offset in range(0, 0x20, 4):
    insn = struct.unpack_from('<I', body, offset)[0]
    assert insn == 0xe59ff018
    literal_offset = offset + 8 + (insn & 0xfff)
    target = struct.unpack_from('<I', body, literal_offset)[0]
    assert base <= target < base + len(body)
    assert target % 4 == 0
    print(f'Vettore {base + offset:#010x}: {insn:08x}, LDR PC [PC,+0x18], '
          f'literal {base + literal_offset:#010x} -> {target:#010x} (A32)')
reset = struct.unpack_from('<I', body, 0x20)[0]
assert reset == 0x20005050
assert struct.unpack_from('<I', body, reset - base)[0] == 0xee110f10
print(f'PASS reset handler {reset:#010x}; prima istruzione A32 0xee110f10, MRC p15')
print(f'Intervallo raw alla base documentata: [{base:#x},{base + len(body):#x})')
