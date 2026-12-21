#!/usr/bin/env python3
"""Read-only check of byte_edges.sv results. Python 3.10+, standard library.

With no arguments, verify the two supplied transcripts and edge_matrix.csv.
With one argument, classify a fresh XSim transcript from this testbench.
In either mode, a properly formed result can include a reproduced failure.
Read the verdict, not just the exit code. No board or tool access.
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Public table row -> (start offset, total active bytes). The original
# author's host outcomes are deliberately absent from the packet oracle.
INPUT = {12: (127,129), 13: (126,130), 14: (125,131), 15: (124,132),
         16: (120,136), 18: (80,177), 19: (80,178), 20: (80,179),
         21: (80,180), 22: (80,181), 23: (80,182), 24: (80,183), 25: (80,184)}
TX = re.compile(r'TX id=(\d+) beat=(\d+) data=([a-fA-F0-9]{16}) keep=([a-fA-F0-9]{2}) last=([01])')
RESULT = re.compile(r'RESULT id=(\d+) addr=([a-fA-F0-9]{16}) len_dw=(\d+) rq=(\d+) want=(\d+) got=(\d+) mismatch=([01])')
TOTAL = re.compile(r'SCOPE_DONE cases=26 mismatches=(\d+)')


def require(ok, why):
    if not ok:
        raise ValueError(why)


def vector(row, high):
    # Isolate only the first or last piece at a 128-byte boundary.
    start, count = INPUT[row]
    left, right = (start, 128) if row <= 16 else (256, start + count)
    aligned = left & ~3
    dw = (right - aligned + 3) // 4
    mask = sum(1 << (i-aligned) for i in range(left, right))
    addr = (0x38efda000 if high else 0x8efda000) + aligned
    header = [(0x60000000 if high else 0x40000000) | dw, 0x01008000 | mask]
    if high:
        header.append(addr >> 32)
    header.append(addr & 0xffffffff)
    # This fixture checks every driven data byte, including disabled lanes.
    payload = [0x2024fbef, 0x16147f3f][:dw]
    return addr, mask, header, payload


def read_run(path):
    known = [r + k for k in (0, 100) for r in INPUT]
    results, beats, totals = {}, [], []
    for raw in path.read_text(encoding='utf-8',errors='replace').splitlines():
        line = raw.strip()
        require(not line.upper().startswith(('FATAL:', 'ERROR:')), line)
        if line.startswith('TX id='):
            m = TX.fullmatch(line)
            require(m and not totals and len(results) < 26, line)
            i, n, word, keep, last = m.groups()
            require(int(i)==known[len(results)] and int(n)==len(beats)+1, line)
            beats.append((int(word,16), int(keep,16), int(last)))
        elif line.startswith('RESULT id='):
            m = RESULT.fullmatch(line)
            require(m and not totals and len(results) < 26, line)
            number, dest, length, accepted, want, got, flag = m.groups()
            i = int(number)
            require(i == known[len(results)] and accepted=='3', line)
            addr, be, header, payload = vector(i % 100, i >= 100)
            expected = header + payload
            need = (len(expected)+1)//2
            require([int(dest,16),int(length),int(want),int(got)] ==
                    [addr,len(payload),need,len(beats)], line)
            seq = ''.join(str(b[2]) for b in beats)
            words = []
            for j,(data, keep, last) in enumerate(beats):
                require(keep == (15 if 2*j+1==len(expected) else 255), f'keep id={i}')
                words.append(data & 0xffffffff)
                if keep==255:
                    words.append(data >> 32)
            require(seq=='0'*(len(beats)-1)+'1', f'end markers id={i}')
            if words==expected and len(beats)==need:
                omitted = 0
            elif len(header)==4 and len(payload)==1 and words==header and len(beats)==2:
                omitted = 1
            else:
                raise ValueError(f'Unexpected TX sequence id={i}')
            require(omitted==int(flag), f'checker disagreement id={i}')
            results[i] = (len(beats),seq,omitted)
            beats = []
        elif line.startswith('SCOPE_DONE'):
            m = TOTAL.fullmatch(line)
            require(m and len(results)==26 and not beats, line)
            totals.append(int(m.group(1)))
    missing = [i for i in results if results[i][2]]
    require(list(results)==known and not beats and totals==[len(missing)], 'Incomplete or inconsistent run')
    print(path.name, 'cases=26', 'early_last='+str(len(missing)), 'ids='+str(missing))
    return results


def check_reference():
    stock = read_run(HERE/'edge_stock.txt')
    local = read_run(HERE/'edge_local.txt')
    with (HERE/'edge_matrix.csv').open(encoding='ascii',newline='') as f:
        rows = list(csv.DictReader(f, strict=True))
    require(len(rows)==26 and {int(x['case_id']) for x in rows}==set(stock),'matrix IDs')
    for x in rows:
        i=int(x['case_id'])
        row,high = i%100, i>=100
        a,b,h,p=vector(row,high)
        require((int(x['row']),int(x['offset_hex'],16),int(x['total_B']),x['edge'],x['region'])==
                (row,*INPUT[row],'head' if row<=16 else 'tail','high' if high else 'low'), 'input row')
        require((int(x['synthetic_dest_hex'],16),int(x['BE_hex'],16),int(x['DW']),int(x['enabled_B']),int(x['expected_beats']))==
                (a,b,len(p),b.bit_count(),(len(h)+len(p)+1)//2), 'request')
        for label, r in [('stock',stock),('local',local)]:
            require((int(x[label+'_beats']),x[label+'_TLAST_seq'],int(x[label+'_mismatch']))==r[i], 'matrix result')
    # Only now compare the derived signature to the author's reported host losses.
    differences = [int(x['case_id']) for x in rows
                   if int(x['forum_missing_B']) != int(x['enabled_B'])*stock[int(x['case_id'])][2]]
    print('Cases where omitted enabled bytes differ from the public pattern:', differences)
    require(not differences, 'table comparison')
    print('EDGE_RECORDS_VERIFIED (isolated simulated requests only)')


if __name__=='__main__':
    if len(sys.argv)==1:
        check_reference()
    elif len(sys.argv)==2:
        read_run(Path(sys.argv[1]))
    else:
        raise SystemExit('Usage: python3 -I -B check_edges.py [xsim_transcript.txt]')

# Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip
