# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Small bounded GDB/MI pipe controller; no Python breakpoint stop callbacks."""
import json
import os
import select
import time

class MI:
    def __init__(self,proc,log):
        self.proc=proc;self.log=log;self.buf=b'';self.token=0;self.stopped=True
    def line(self,seconds=10):
        deadline=time.monotonic()+seconds
        while b'\n' not in self.buf:
            left=deadline-time.monotonic()
            if left<=0 or not select.select([self.proc.stdout],[],[],left)[0]:raise TimeoutError('GDB MI response')
            b=os.read(self.proc.stdout.fileno(),65536)
            if not b:raise RuntimeError('GDB MI EOF')
            self.buf+=b
        line,self.buf=self.buf.split(b'\n',1)
        s=line.decode(errors='replace').strip()
        self.log.write(line+b'\n');self.log.flush()
        if s.startswith('*stopped'):self.stopped=True
        elif s.startswith('*running'):self.stopped=False
        return s
    def cmd(self,command,seconds=10):
        self.token+=1;prefix=str(self.token)+'^'
        self.proc.stdin.write((str(self.token)+command+'\n').encode());self.proc.stdin.flush()
        deadline=time.monotonic()+seconds
        while True:
            s=self.line(max(.01,deadline-time.monotonic()))
            if s.startswith(prefix):
                result=s[len(prefix):]
                if result.startswith('error'):raise RuntimeError(s)
                return result
    def console(self,text,seconds=10):return self.cmd('-interpreter-exec console '+json.dumps(text),seconds)
    def pause(self):
        # MI state is observed rather than inferred from the last console command.
        self.stopped=False
        self.cmd('-exec-interrupt --all')
        deadline=time.monotonic()+10
        while not self.stopped:self.line(max(.01,deadline-time.monotonic()))
