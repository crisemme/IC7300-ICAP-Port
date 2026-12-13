# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
import argparse
import hashlib, os, shutil, subprocess
from pathlib import Path
parser = argparse.ArgumentParser(description='Run the frozen v1.0 generator rejection checks in an isolated directory.')
parser.add_argument('patcher_directory', type=Path)
parser.add_argument('stock_dat', type=Path)
parser.add_argument('existing_generated_dat', type=Path)
parser.add_argument('scratch_directory', type=Path, help='new directory on the same filesystem as stock_dat')
args = parser.parse_args()
p = args.patcher_directory
stock = args.stock_dat
candidate = args.existing_generated_dat
work = args.scratch_directory
if work.resolve().is_relative_to(p.resolve()):
    parser.error('scratch_directory must be outside patcher_directory')
for input_file in (p/'generate.py', p/'loader.bin', stock, candidate):
    if not input_file.is_file():
        parser.error(f'missing input file: {input_file}')
work.mkdir()
copied=work/'copied-patcher'
shutil.copytree(p, copied)
blob=copied/'loader.bin'
blob.chmod(0o600)
blob.write_bytes(bytes(blob.stat().st_size))
wrong=work/'wrong.dat'
b=bytearray(stock.read_bytes())
b[1]^=1
wrong.write_bytes(b)
short=work/'short.dat'
short.write_bytes(b[:50])
alias=work/'alias.dat'
os.link(stock,alias)
output=work/'unexpected.dat'
def reject(label, source, target, reason, script=p, flags=()):
    result=subprocess.run(['python3','-B',*flags,str(script/'generate.py'),str(source),str(target)],capture_output=True,text=True)
    assert result.returncode==1 and reason in result.stderr, result
    assert not output.exists()
    print(label, 'PASS', result.stderr.strip())
reject('wrong-size', short, output, 'unsupported input size')
reject('same-size corrupt', wrong, output, 'original firmware SHA-256 mismatch')
reject('modified input', candidate, output, 'original firmware SHA-256 mismatch')
reject('same path', stock, stock, 'output already exists')
reject('hard-link alias', stock, alias, 'output already exists')
reject('existing output', stock, candidate, 'output already exists')
reject('tampered loader', stock, output, 'loader SHA-256 mismatch',copied)
reject('optimized Python', stock, output, 'without optimization',flags=('-O',))
assert hashlib.sha256(stock.read_bytes()).hexdigest()=='8cf5324a126f105cd2307c30b191b9dd8183f86b2c8bf229e61bf9a6a8c32f32'
