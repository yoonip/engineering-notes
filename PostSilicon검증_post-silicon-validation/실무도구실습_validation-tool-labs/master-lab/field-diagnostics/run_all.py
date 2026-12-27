#!/usr/bin/env python3
"""One-shot host diagnostics suite, with source copies and raw output. No hardware."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
SOURCES = ('diagnostics.py', 'test_diagnostics.py', 'file_compare.c', 'run_all.py')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out', type=Path)
    a = p.parse_args()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    for name in SOURCES:
        shutil.copyfile(ROOT/name, out/name)
    cases = []

    def run(name, argv, expected=0, marker=None):
        start = time.monotonic()
        stdout = stderr = b''
        rc = None
        reason = None
        try:
            proc = subprocess.run(argv, cwd=out, capture_output=True, timeout=60)
            rc, stdout, stderr = proc.returncode, proc.stdout, proc.stderr
            status = 'PASS' if rc == expected and (marker is None or marker in stdout) else 'FAIL'
        except subprocess.TimeoutExpired as exc:
            stdout, stderr = exc.stdout or b'', exc.stderr or b''
            status, reason = 'FAIL', 'timeout'
        except OSError as exc:
            status, reason = 'BLOCKED', str(exc)
        (out/(name+'.stdout')).write_bytes(stdout)
        (out/(name+'.stderr')).write_bytes(stderr)
        cases.append(dict(id=name, argv=argv, expected_rc=expected, rc=rc, status=status,
                          reason=reason, elapsed_s=time.monotonic()-start))
        return status == 'PASS'

    run('python-tests', [sys.executable, '-B', '-m', 'unittest', '-v', 'test_diagnostics'])
    data = bytes(range(256))*513
    (out/'golden.bin').write_bytes(data)
    (out/'same.bin').write_bytes(data)
    bad = bytearray(data); bad[65535] ^= 1; bad[65536] ^= 1
    (out/'bad.bin').write_bytes(bad)
    (out/'short.bin').write_bytes(data[:-3])
    (out/'long.bin').write_bytes(data+b'12345')
    (out/'empty.bin').write_bytes(b'')
    for cc in ('gcc', 'clang'):
        run(cc+'-version', [cc, '--version'])
        for variant in ('O0', 'O2', 'O3', 'san'):
            if variant == 'san' and cc != 'clang': continue
            name = cc+'-'+variant
            flags = ['-O'+variant[-1]] if variant != 'san' else ['-O1', '-fsanitize=address,undefined', '-fno-omit-frame-pointer']
            exe = str(out/name)
            if not run(name+'-build', [cc, '-std=c11', '-g', '-Wall', '-Wextra', '-Werror', '-Wconversion', '-Wshadow', *flags, 'file_compare.c', '-o', exe]):
                for label in ('same', 'bad', 'short', 'long', 'empty', 'absent', 'directory'):
                    cases.append(dict(id=name+'-'+label, status='BLOCKED', reason='build failed'))
                continue
            run(name+'-same', [exe, 'golden.bin', 'same.bin'], marker=b'MATCH bytes=131328 mismatches=0')
            run(name+'-bad', [exe, 'golden.bin', 'bad.bin'], 1, b'mismatches=2 first=65535')
            run(name+'-short', [exe, 'golden.bin', 'short.bin'], 1, b'mismatches=3 first=131325')
            run(name+'-long', [exe, 'golden.bin', 'long.bin'], 1, b'mismatches=5 first=131328')
            run(name+'-empty', [exe, 'empty.bin', 'empty.bin'], marker=b'MATCH bytes=0 mismatches=0')
            run(name+'-absent', [exe, 'golden.bin', 'nonexistent.bin'], 2)
            run(name+'-directory', [exe, 'golden.bin', '.'], 2)
    counts = {s: sum(c['status'] == s for c in cases) for s in ('PASS', 'FAIL', 'BLOCKED')}
    status = 'FAIL' if counts['FAIL'] else 'BLOCKED' if counts['BLOCKED'] else 'PASS'
    report = dict(evidence_level='HOST_OFFLINE', status=status, counts=counts,
                  platform=platform.platform(), python=sys.version, cases=cases)
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    hashes = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir()) if f.is_file()}
    (out/'sha256.json').write_text(json.dumps(hashes, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(status=status, counts=counts, manifest_files=len(hashes))))
    return {'PASS': 0, 'FAIL': 1, 'BLOCKED': 2}[status]


if __name__ == '__main__':
    sys.exit(main())
