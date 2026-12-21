#!/usr/bin/env python3
"""Validate the evidence bundle. Python 3.10+, standard library, no board or simulator."""
from pathlib import Path
import sys
import re
import hashlib
import subprocess

HERE = Path(__file__).resolve().parent
CHECKS = [('verify_evidence.py',), ('review_rq.py',),
          ('make_vectors.py','rq_capture.csv','stock_vectors.txt'), ('check_edges.py',)]


def verify():
    manifest = {}
    for line in (HERE/'SHA256SUMS').read_text('ascii').splitlines():
        m = re.fullmatch(r'([0-9a-f]{64})  ([a-zA-Z0-9_]+\.[a-zA-Z0-9]+)', line)
        if not m or m[2] in manifest:
            raise ValueError('Invalid or duplicate manifest entry')
        name = m[2]
        p = HERE/name
        if p.is_symlink() or not p.is_file() or p.resolve().parent!=HERE:
            raise ValueError('Missing or redirected file: '+name)
        if hashlib.sha256(p.read_bytes()).hexdigest()!=m[1]:
            raise ValueError('Checksum mismatch: '+name)
        manifest[name] = m[1]
    if len(manifest)!=33 or not all(s in manifest for group in CHECKS for s in group):
        raise ValueError('Incomplete manifest')
    print('SHA-256 verified for 33 files.',flush=True)
    for cmd in CHECKS:
        print('Checking',cmd[0],flush=True)
        subprocess.run([sys.executable,'-I','-B',*cmd],cwd=HERE,check=True)
    print('PACKAGE_RECORDS_VERIFIED. No simulator or hardware was run.')


if __name__=='__main__':
    verify()

# Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip
