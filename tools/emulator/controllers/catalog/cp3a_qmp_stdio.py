#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""One bounded QMP-over-stdio smoke test; no sockets or firmware execution."""
import json
import os
from pathlib import Path
import select
import subprocess
import time

ROOT=Path(os.environ['E3_CATALOG_WORKSPACE']).resolve()
OUT=ROOT/'docs/checkpoint3a'
QEMU=Path(os.environ['E3_QEMU']).resolve()

class StdioQMP:
    def __init__(self,proc):
        self.proc=proc;self.buf=b''
        self.greeting=self.read()
        self.cmd('qmp_capabilities')
    def read(self):
        import os
        deadline=time.monotonic()+5
        while b'\n' not in self.buf:
            left=deadline-time.monotonic()
            if left<=0 or not select.select([self.proc.stdout],[],[],left)[0]:
                raise TimeoutError('QMP response exceeded 5 seconds')
            chunk=os.read(self.proc.stdout.fileno(),65536)
            if not chunk:raise RuntimeError('QMP EOF')
            self.buf+=chunk
        line,self.buf=self.buf.split(b'\n',1)
        return json.loads(line)
    def cmd(self,execute,**arguments):
        self.proc.stdin.write(json.dumps(dict(execute=execute,arguments=arguments)).encode()+b'\n')
        self.proc.stdin.flush()
        while True:
            msg=self.read()
            if 'return' in msg:return msg['return']
            if 'error' in msg:raise RuntimeError(msg)

def main():
    argv=[str(QEMU),'-M','rz-a1h','-display','none','-monitor','none',
          '-serial','none','-S','-qmp','stdio']
    result={'argv':argv}
    with (OUT/'qmp_stdio_stderr.log').open('wb') as err:
        p=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err)
        q=None
        try:
            q=StdioQMP(p)
            result.update(greeting=q.greeting,version=q.cmd('query-version'),status=q.cmd('query-status'))
        finally:
            if q:q.cmd('quit');result['shutdown']='QMP quit'
            else:p.terminate();result['shutdown']='SIGTERM startup failure'
            try:result['exit']=p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();result['exit']=p.wait(timeout=5)
            (OUT/'qmp_stdio_result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))

if __name__=='__main__':main()
