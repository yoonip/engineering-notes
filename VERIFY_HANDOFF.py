#!/usr/bin/env python3
"""Verify the tracked source snapshot in a GitHub ZIP or extracted directory.
Pure standard library; read only. No builds, network, hardware or extraction.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
from zipfile import ZipFile

MANIFEST = 'HANDOFF_GIT_TREE.tsv'
HEADER = 'git_blob_sha1\tmode\tbytes\tpath'
POST = 'PostSilicon검증_post-silicon-validation/'


def parse_manifest(data):
    lines = data.decode('utf-8').splitlines()
    if not lines or lines[0] != HEADER:
        raise ValueError('invalid manifest header')
    entries = {}
    for line in lines[1:]:
        sha, mode, size, name = line.split('\t', 3)
        p = PurePosixPath(name)
        if (not re.fullmatch(r'[0-9a-f]{40}', sha) or mode not in ('100644', '100755')
                or p.is_absolute() or not name or '\\' in name
                or any(v in ('', '.', '..') for v in name.split('/')) or name in entries):
            raise ValueError(f'invalid manifest entry: {name!r}')
        n = int(size)
        if n < 0:
            raise ValueError(f'invalid size: {name!r}')
        entries[name] = (sha, n)
    if not entries:
        raise ValueError('manifest is empty')
    return entries


def digest_stream(stream, expected_size):
    h = hashlib.sha1(usedforsecurity=False)
    h.update(f'blob {expected_size}\0'.encode('ascii'))
    count = 0
    while True:
        chunk = stream.read(1024 * 1024)
        if not chunk:
            break
        count += len(chunk)
        h.update(chunk)
    return count, h.hexdigest()


def verify(path, scope):
    errors = []
    checked = 0
    checked_bytes = 0
    if path.is_file() and path.suffix.lower() == '.zip':
        with ZipFile(path) as z:
            members = [i for i in z.infolist() if not i.is_dir()]
            name_list = [i.filename for i in members]
            if len(name_list) != len(set(name_list)):
                raise ValueError('duplicate ZIP file entries')
            manifests = [n for n in name_list if n == MANIFEST or n.endswith('/' + MANIFEST)]
            manifests = [n for n in manifests if len(PurePosixPath(n).parts) <= 2]
            if len(manifests) != 1:
                raise ValueError('ZIP must contain exactly one root manifest')
            prefix = manifests[0][:-len(MANIFEST)]
            entries = parse_manifest(z.read(manifests[0]))
            by_name = {i.filename: i for i in members}
            for name, (sha, size) in entries.items():
                if scope == 'post' and not name.startswith(POST):
                    continue
                member = by_name.get(prefix + name)
                if member is None:
                    errors.append({'path': name, 'error': 'MISSING'})
                    continue
                if member.file_size != size:
                    errors.append({'path': name, 'error': 'SIZE', 'expected': size, 'actual': member.file_size})
                    continue
                try:
                    with z.open(member) as stream:
                        count, actual = digest_stream(stream, size)
                except (OSError, RuntimeError, ValueError) as exc:
                    errors.append({'path': name, 'error': 'READ', 'detail': str(exc)})
                    continue
                checked += 1
                checked_bytes += count
                if count != size or actual != sha:
                    errors.append({'path': name, 'error': 'GIT_BLOB_MISMATCH', 'expected': sha, 'actual': actual})
    else:
        root = path.resolve(strict=True)
        if not root.is_dir():
            raise ValueError('provide an export ZIP or extracted repository root')
        manifest = root / MANIFEST
        if manifest.is_symlink():
            raise ValueError('manifest must not be a symlink')
        entries = parse_manifest(manifest.read_bytes())
        for name, (sha, size) in entries.items():
            if scope == 'post' and not name.startswith(POST):
                continue
            f = root.joinpath(*name.split('/'))
            if not f.is_file():
                errors.append({'path': name, 'error': 'MISSING'})
                continue
            if f.is_symlink() or not f.resolve().is_relative_to(root):
                errors.append({'path': name, 'error': 'UNSAFE_PATH'})
                continue
            try:
                with f.open('rb') as stream:
                    count, actual = digest_stream(stream, size)
            except OSError as exc:
                errors.append({'path': name, 'error': 'READ', 'detail': str(exc)})
                continue
            checked += 1
            checked_bytes += count
            if count != size or actual != sha:
                errors.append({'path': name, 'error': 'GIT_BLOB_MISMATCH', 'expected_bytes': size, 'actual_bytes': count, 'expected': sha, 'actual': actual})
    expected = sum(scope == 'all' or name.startswith(POST) for name in entries)
    return {'status': 'PASS' if not errors and checked == expected else 'FAIL', 'scope': scope,
            'expected_files': expected, 'checked_files': checked, 'checked_bytes': checked_bytes,
            'error_count': len(errors), 'errors': errors}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('path', nargs='?', type=Path, default=Path(__file__).resolve().parent)
    p.add_argument('--scope', choices=('all', 'post'), default='all')
    a = p.parse_args()
    try:
        result = verify(a.path, a.scope)
    except (OSError, ValueError, RuntimeError, KeyError, UnicodeError) as exc:
        print(json.dumps({'status': 'ERROR', 'error': str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
