#!/usr/bin/env python3
"""Offline diagnostic helpers. Inputs are captured files, never live devices."""
import argparse
import json
from pathlib import Path
import re
import sys


def integer(x, lo=0, hi=(1 << 64) - 1):
    if type(x) is int:
        n = x
    elif isinstance(x, str):
        n = int(x, 0)
    else:
        raise ValueError('integer required')
    if not lo <= n <= hi:
        raise ValueError('integer out of range')
    return n


def pci_config(data):
    """Conventional PCI config header and capability list, offline little-endian bytes."""
    if not 64 <= len(data) <= 4096:
        raise ValueError('config capture must be 64..4096 bytes')
    def u(off, size):
        if off < 0 or off + size > min(len(data), 256):
            raise ValueError('truncated conventional configuration space')
        return int.from_bytes(data[off:off + size], 'little')
    vendor, device = u(0, 2), u(2, 2)
    if vendor == 0xffff:
        raise ValueError('no valid device vendor ID')
    h = u(14, 1) & 0x7f
    if h not in (0, 1):
        raise ValueError('only header types 0 and 1 supported')
    out = {'vendor': hex(vendor), 'device': hex(device), 'header_type': h,
           'class_code': hex(u(9, 3)), 'capabilities': [], 'pcie_link': None}
    if not u(6, 2) & 0x10:
        return out
    p, seen = u(0x34, 1), set()
    while p:
        if p in seen or p < 0x40 or p > 0xfc or p % 4:
            raise ValueError('invalid or cyclic capability pointer')
        seen.add(p)
        cid, nxt = u(p, 1), u(p + 1, 1)
        out['capabilities'].append({'offset': p, 'id': cid})
        if cid == 0x10:
            if out.get('pcie_type') is not None:
                raise ValueError('duplicate PCIe capability')
            flags = u(p + 2, 2)
            typ = (flags >> 4) & 0xf
            out['pcie_type'] = typ
            out['pcie_version'] = flags & 0xf
            # RC integrated endpoint/event collector have no PCIe link registers.
            if typ in (0, 1, 4, 5, 6, 7, 8):
                cap, status = u(p + 0x0c, 4), u(p + 0x12, 2)
                speeds = {1: 2.5, 2: 5, 3: 8, 4: 16, 5: 32, 6: 64}
                out['pcie_link'] = {
                    'capability_speed_code': cap & 15, 'max_width': (cap >> 4) & 63,
                    'current_speed_code': status & 15, 'current_width': (status >> 4) & 63,
                    'current_gtps': speeds.get(status & 15), 'training': bool(status & 0x800),
                    'dll_active_report': bool(status & 0x2000) if cap & (1 << 20) else None}
        p = nxt
    return out


def memory_tlp(words):
    """Restricted non-FLIT MRd/MWr decoder: canonical header DWORD integers."""
    w = [integer(x, hi=0xffffffff) for x in words]
    if len(w) < 3:
        raise ValueError('short TLP')
    fmt, typ = w[0] >> 29, (w[0] >> 24) & 31
    if fmt not in (0, 1, 2, 3) or typ != 0:
        raise ValueError('only ordinary memory read/write requests supported')
    # Exclude TH, TD and extended tags; no prefix, digest, FLIT or TPH support.
    if w[0] & ((1 << 16) | (1 << 15) | (1 << 23) | (1 << 19)):
        raise ValueError('unsupported hint, digest or extended-tag field')
    hdr = 4 if fmt & 1 else 3
    write = bool(fmt & 2)
    length = (w[0] & 1023) or 1024
    if len(w) != hdr + (length if write else 0):
        raise ValueError('header/payload length mismatch')
    if w[hdr - 1] & 3:
        raise ValueError('unsupported low address bits')
    address = ((w[2] << 32) | w[3]) if hdr == 4 else w[2]
    if (address & 4095) + length * 4 > 4096:
        raise ValueError('request DW span crosses 4 KiB boundary')
    first, last = w[1] & 15, (w[1] >> 4) & 15
    if length == 1 and last != 0:
        raise ValueError('one-DW request has nonzero Last BE')
    if length > 1 and (first == 0 or last == 0):
        raise ValueError('multi-DW request has zero First/Last BE')
    return {'operation': 'MWr' if write else 'MRd', 'header_dw': hdr,
            'length_dw': length, 'dw_span_bytes': length * 4, 'address': hex(address),
            'requester_id': hex(w[1] >> 16), 'tag8': (w[1] >> 8) & 255,
            'first_be': first, 'last_be': last, 'payload_dw': len(w) - hdr,
            'poisoned': bool(w[0] & (1 << 14))}


def boot_markers(lines, expected):
    """Normalized CSV-like lines: timestamp_us,STAGE|ERROR,label. One boot only."""
    if not expected or len(set(expected)) != len(expected) or not all(expected):
        raise ValueError('expected stage names must be unique and nonempty')
    seen, problems, previous, error = [], [], -1, None
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        fields = line.strip().split(',', 2)
        if len(fields) != 3:
            raise ValueError('invalid normalized marker at line ' + str(n))
        t, kind, label = integer(fields[0]), fields[1], fields[2]
        if t < previous or kind not in ('STAGE', 'ERROR') or not label:
            raise ValueError('invalid marker order/type/label')
        previous = t
        if kind == 'ERROR' and error is None:
            error = {'time_us': t, 'label': label}
        if kind == 'STAGE':
            if len(seen) >= len(expected) or label != expected[len(seen)]:
                problems.append({'time_us': t, 'unexpected_stage': label})
            else:
                seen.append(label)
    status = 'FAIL' if problems or error else 'PASS' if seen == expected else 'INCOMPLETE'
    return {'status': status, 'stages': seen, 'missing': expected[len(seen):],
            'first_error': error, 'order_errors': problems}


def registers(spec, observed):
    """Compare offline snapshots using explicit stable-bit masks; no device reads."""
    if not isinstance(spec, list) or not spec or not isinstance(observed, dict):
        raise ValueError('nonempty register list and snapshot mapping required')
    results, seen = [], set()
    for r in spec:
        name, width, safe = r['name'], integer(r['width'], 1, 64), r['read_safe']
        if not isinstance(name, str) or not name or name in seen or type(safe) is not bool:
            raise ValueError('duplicate/invalid register or read_safe')
        seen.add(name)
        mask = integer(r['mask'], hi=(1 << width) - 1)
        expected = integer(r['expected'], hi=(1 << width) - 1)
        row = {'name': name, 'mask': hex(mask)}
        if not safe or mask == 0:
            row['status'] = 'SKIP'
        elif name not in observed:
            row['status'] = 'MISSING'
        else:
            value = integer(observed[name], hi=(1 << width) - 1)
            diff = (value ^ expected) & mask
            row.update(status='FAIL' if diff else 'PASS', diff=hex(diff))
        results.append(row)
    return {'rows': results, 'unexpected_observed': sorted(set(observed) - seen),
            'status': verdict([r['status'] for r in results])}


def verdict(states):
    if 'FAIL' in states:
        return 'FAIL'
    if any(s in ('MISSING', 'BLOCKED', 'NOT_RUN', 'INCOMPLETE') for s in states) or 'PASS' not in states:
        return 'INCOMPLETE'
    return 'PASS'


def coverage(required, results):
    """Plan-versus-result join; duplicate records rejected, missing remains missing."""
    if not isinstance(required, list) or not required or not all(isinstance(x, str) and x for x in required):
        raise ValueError('nonempty string test IDs required')
    if len(set(required)) != len(required) or not isinstance(results, list):
        raise ValueError('duplicate plan ID or invalid results')
    by_id = {}
    for r in results:
        k, s = r['id'], r['status']
        if not isinstance(k, str) or not k or k in by_id or s not in ('PASS', 'FAIL', 'BLOCKED', 'NOT_RUN', 'SKIP'):
            raise ValueError('invalid or duplicate result')
        by_id[k] = s
    rows = [{'id': k, 'status': by_id.get(k, 'MISSING')} for k in required]
    # All plan IDs are required here; SKIP is incomplete unless the plan is revised.
    states = [r['status'] if r['status'] != 'SKIP' else 'INCOMPLETE' for r in rows]
    return {'required': len(required), 'passed': states.count('PASS'),
            'executed': states.count('PASS') + states.count('FAIL'), 'rows': rows,
            'unexpected': sorted(set(by_id) - set(required)), 'status': verdict(states)}


def dma_events(events):
    """Normalized submit/complete events: unique IDs, one monotonic timebase, SHA256 strings."""
    pending, done, results, previous = {}, set(), [], -1
    def digest(x):
        if not isinstance(x, str) or not re.fullmatch(r'[0-9a-f]{64}', x):
            raise ValueError('expected lowercase SHA256')
        return x
    for e in events:
        t, k, kind = integer(e['time_us']), e['id'], e['kind']
        if t < previous or not isinstance(k, str) or not k:
            raise ValueError('invalid event time or ID')
        previous = t
        if kind == 'submit':
            if k in pending or k in done:
                raise ValueError('duplicate submit ID')
            pending[k] = (t, integer(e['bytes'], 1), digest(e['sha256']), integer(e['deadline_us'], 1))
        elif kind == 'complete':
            if k not in pending:
                raise ValueError('orphan or duplicate completion')
            start, count, sha, deadline = pending.pop(k)
            done.add(k)
            issues = []
            if integer(e['bytes']) != count: issues.append('SHORT_OR_LONG')
            if digest(e['sha256']) != sha: issues.append('DATA_MISMATCH')
            if t - start > deadline: issues.append('DEADLINE')
            if e['device_status'] != 'OK': issues.append('DEVICE_ERROR')
            results.append({'id': k, 'status': 'FAIL' if issues else 'PASS',
                            'latency_us': t - start, 'issues': issues})
        else:
            raise ValueError('unknown event kind')
    for k, (start, _, _, deadline) in pending.items():
        late = previous - start > deadline
        results.append({'id': k, 'status': 'FAIL' if late else 'INCOMPLETE',
                        'issues': ['DEADLINE' if late else 'NO_COMPLETION']})
    return {'rows': results, 'status': verdict([r['status'] for r in results])}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode', choices=('pci', 'tlp', 'boot', 'registers', 'coverage', 'dma'))
    p.add_argument('input', type=Path)
    a = p.parse_args()
    try:
        if a.mode == 'pci':
            with a.input.open('rb') as f:
                result = pci_config(f.read(4097))
        else:
            d = json.loads(a.input.read_text(encoding='utf-8'))
            if a.mode == 'tlp': result = memory_tlp(d)
            elif a.mode == 'boot': result = boot_markers(d['lines'], d['expected'])
            elif a.mode == 'registers': result = registers(d['spec'], d['observed'])
            elif a.mode == 'coverage': result = coverage(d['required'], d['results'])
            else: result = dma_events(d)
        print(json.dumps({'evidence_level': 'OFFLINE_ANALYSIS', 'result': result}, indent=2))
        return 0  # parsing succeeded, not necessarily a validation PASS
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print('invalid evidence: ' + str(e), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
