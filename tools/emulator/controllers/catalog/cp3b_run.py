#!/usr/bin/env python3
# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Bounded checkpoint 3B command log; output is stored, never dumped wholesale."""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(os.environ['E3_CATALOG_WORKSPACE']).resolve()
OUT=ROOT/'docs/checkpoint3b'
OUT.mkdir(exist_ok=True)
def run(name,argv,seconds=30):
    start=time.monotonic()
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',GIT_OPTIONAL_LOCKS='0',ICOM_FW_DIR=str(ROOT/'firmware_original'))
    entry=dict(time=datetime.datetime.now().astimezone().isoformat(),name=name,argv=argv,cwd=str(ROOT),timeout=seconds)
    # Persist intent before long commands; a restart must not hide an attempted launch.
    with (OUT/'commands.jsonl').open('a') as f:f.write(json.dumps(dict(entry,event='start'))+'\n')
    try:
        p=subprocess.run(argv,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=seconds)
        output,rc=p.stdout,p.returncode
    except subprocess.TimeoutExpired as e:output,rc=e.stdout or b'',124
    (OUT/(name+'.log')).write_bytes(output)
    entry.update(event='end',exit=rc,duration=round(time.monotonic()-start,3),free_bytes=os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize)
    with (OUT/'commands.jsonl').open('a') as f:f.write(json.dumps(entry)+'\n')
    print(name,'exit',rc,'seconds',entry['duration'],flush=True)
    return rc
if __name__=='__main__':raise SystemExit(run(sys.argv[1],sys.argv[3:],int(sys.argv[2])))
