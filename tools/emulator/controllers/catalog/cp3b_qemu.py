#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""At most three QEMU launches. Reuses proven QMP stdio and GDB FIFO transports."""
import json
import os
from pathlib import Path
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from cp3a_qmp_stdio import StdioQMP
from cp3b_run import run
from cp3b_mi import MI

ROOT=Path(os.environ['E3_CATALOG_WORKSPACE']).resolve();OUT=ROOT/'docs/checkpoint3b';WORK=ROOT/'emulator/checkpoint3b'
MACHINE=ROOT/'emulator/ic7300-homebrew/qemu-machine'

def main():
    number=len(list(OUT.glob('run[0-9][0-9]')))+1
    assert number<=3,'three-run QEMU ceiling reached'
    runout=OUT/f'run{number:02}';runout.mkdir()
    fifo=Path(tempfile.mkdtemp(prefix='ic7300-cp3b-'))/'gdb'
    for suffix in ['.in','.out']:os.mkfifo(str(fifo)+suffix,0o600)
    shutil.copyfile(Path(os.environ['E3_EEPROM']).resolve(),runout/'eeprom.img')
    argv=[str(Path(os.environ['E3_QEMU']).resolve()),'-M','rz-a1h','-display','none',
          '-monitor','none','-serial','none','-kernel',str(WORK/'flash_catalog_fix.bin'),
          '-global',f'rza1h-riic.image={runout}/eeprom.img','-qmp','stdio',
          '-gdb',f'pipe:{fifo}','-drive',f'if=sd,format=raw,file={WORK}/catalog_test_sd.img','-S']
    state={'number':number,'argv':argv,'started':time.time(),'phases':[]}
    def persist(): (runout/'result.json').write_text(json.dumps(state,indent=2)+'\n')
    persist()
    err=(runout/'qemu_stderr.log').open('wb')
    p=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,
                       preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)),
                       env=dict(os.environ,SDL_VIDEODRIVER='dummy'))
    q=None
    gp=None;glog=None;mi=None
    watchdog=threading.Timer(165,p.terminate);watchdog.start()
    def read(a,n):
        txt=q.cmd('human-monitor-command',**{'command-line':f'xp /{n}bx {a:#x}'})
        return bytes(int(s,16) for s in re.findall(r'0x([0-9a-f]{2})\b',txt))
    def screen():return read(0x203de17f,1)[0]
    def gdb_phase(phase,seconds=45):
        nonlocal gp,glog,mi
        if gp is None:
            gargv=['gdb-multiarch','-nx','-q','--interpreter=mi2']
            state['gdb_argv']=gargv;persist()
            glog=(runout/'gdb_session.log').open('wb')
            gp=subprocess.Popen(gargv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                env=dict(os.environ,CP3B_RUN_DIR=str(runout),CP3B_PERSISTENT='1',PYTHONDONTWRITEBYTECODE='1'))
            mi=MI(gp,glog)
            for setting in ['pagination off','confirm off','architecture arm','remotetimeout 10','mi-async on']:
                mi.cmd('-gdb-set '+setting)
            mi.console('target remote | python3 -B '+str(Path(__file__).with_name('cp3a_gdb_pipe.py'))+' '+str(fifo))
        else:
            mi.pause()
        if phase=='finish':
            mi.cmd('-target-detach');mi.cmd('-gdb-exit')
            (runout/'finish.json').write_text(json.dumps({'detached_once':True,'MI':True})+'\n')
        else:
            mi.console("python import os; os.environ['CP3B_PHASE'] = "+repr(phase))
            mi.console('source '+str(Path(__file__).with_name('cp3b_gdb.py')),seconds)
            assert (runout/(phase+'.json')).exists(),phase+' results absent'
            mi.cmd('-exec-continue')
        state['phases'].append(phase);persist()
        print('PHASE',phase,'PASS',flush=True)
    def event(events):q.cmd('input-send-event',events=events)
    def key(code):
        for down in [True,False]:
            event([{'type':'key','data':{'down':down,'key':{'type':'qcode','data':code}}}]);time.sleep(.18)
        time.sleep(1)
    def touch(x,y):
        event([{'type':'abs','data':{'axis':'x','value':round(x*32767/479)}},
               {'type':'abs','data':{'axis':'y','value':round(y*32767/271)}},
               {'type':'btn','data':{'down':True,'button':'left'}}])
        time.sleep(.18);event([{'type':'btn','data':{'down':False,'button':'left'}}]);time.sleep(1)
    def shot(name):
        q.cmd('screendump',filename=str(runout/(name+'.ppm')))
        assert run(f'run{number:02}_shot_{name}',['magick',str(runout/(name+'.ppm')),str(runout/(name+'.png'))],10)==0
    try:
        q=StdioQMP(p);state['greeting']=q.greeting;persist()
        gdb_phase('boot',35);time.sleep(2)
        shot('boot');assert screen()<0x13,hex(screen())
        key('m');touch(430,180);touch(448,170);touch(150,117)
        touch(448,170);touch(448,170)
        shot('sd_homebrew');assert screen()==0x2f,hex(screen())
        gdb_phase('homebrew')
        touch(150,55);time.sleep(1)
        shot('picker_page1');assert screen()==0x63,hex(screen())
        gdb_phase('picker',65)
        for page in [2,3,4]:touch(448,170);shot('picker_page'+str(page))
        key('esc');time.sleep(.5);shot('back_sd');assert screen()==0x2f
        state['borrowed_registry_restored']=read(0x201996e0,8).hex()
        assert read(0x201996e0,8)==bytes.fromhex('0100000014931920')
        gdb_phase('finish',10)
        state['gdb_exit']=gp.wait(timeout=5)
        assert state['gdb_exit']==0
        state['pass']=True;persist()
    except BaseException as e:
        state['error']=repr(e);persist()
        if q:
            try:shot('failure')
            except Exception:pass
        raise
    finally:
        watchdog.cancel()
        if q:
            try:q.cmd('quit');state['shutdown']='QMP quit'
            except Exception as e:state['quit_error']=repr(e)
        try:state['qemu_exit']=p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.terminate();state['shutdown']='SIGTERM fallback'
            try:state['qemu_exit']=p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill();state['qemu_exit']=p.wait(timeout=5)
        err.close();state['ended']=time.time();persist()
        if gp:
            try:state['gdb_exit']=gp.wait(timeout=5)
            except subprocess.TimeoutExpired:gp.terminate();state['gdb_exit']=gp.wait(timeout=5)
        if glog:glog.close()
        persist()
        print(json.dumps({k:v for k,v in state.items() if k not in ['argv','greeting']}),flush=True)
        # Keep inert private FIFO endpoints as provenance; no deletion requested.

if __name__=='__main__':main()
