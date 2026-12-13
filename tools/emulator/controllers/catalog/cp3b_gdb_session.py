# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""One GDB connection for boot, live menus and probes, synchronized by local files."""
import gdb
import json
import os
from pathlib import Path

out=Path(os.environ['CP3B_RUN_DIR'])
script=Path(__file__).with_name('cp3b_gdb.py')
os.environ['CP3B_PERSISTENT']='1'
def phase(name):
    os.environ['CP3B_PHASE']=name
    exec(compile(script.read_text(),str(script),'exec'),{'__name__':'__main__'})
phase('boot')

class Barrier(gdb.Breakpoint):
    def __init__(self):
        super().__init__('*0x20052f24',type=gdb.BP_HARDWARE_BREAKPOINT,internal=True)
        self.cp3b_barrier=True
        self.last=0;self.request=None
    def stop(self):
        path=out/'request.json'
        if not path.exists():return False
        try:r=json.loads(path.read_text())
        except (ValueError,OSError):return False
        if r['token']<=self.last:return False
        self.last=r['token'];self.request=r
        return True

barrier=Barrier()
while True:
    gdb.execute('continue',to_string=True)
    barrier.enabled=False
    request=barrier.request
    if request['phase']=='finish':break
    phase(request['phase'])
    barrier.enabled=True
barrier.delete()
gdb.execute('detach')
(out/'finish.json').write_text(json.dumps({'detached_once':True})+'\n')
print('CP3B_SESSION_OK')
