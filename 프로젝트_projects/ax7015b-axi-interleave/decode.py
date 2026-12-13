"""Decode the captured 32-byte rows. No hardware, simulation or model required."""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import csv
import json
import re
import struct


def check(value, detail):
    if not value:
        raise ValueError(detail)


def extract(x, low, width):
    return (x >> low) & ((1 << width) - 1)


def unpack(s):
    check(re.fullmatch(r'[0-9a-fA-F]{64}', s), 'expected 32 bytes')
    h, aw, ar, word, data, memory, m, *times = struct.unpack('>IHH4I8B', bytes.fromhex(s))
    check(h >> 16 == 0x6136, 'header')
    return dict(raw=s, round=extract(h, 11, 5), slot=extract(h, 8, 3),
                beat=extract(h, 6, 2), id=extract(h, 4, 2), ticket=h & 15,
                aw=aw, ar=ar, bank=ar >> 4, word=word, read=data, stored=memory,
                drops=[m >> 28, extract(m, 24, 4)], b=extract(m, 21, 3),
                r=extract(m, 16, 5), mask=extract(m, 12, 4), bresp=extract(m, 10, 2),
                rresp=extract(m, 8, 2), cancelled=extract(m, 7, 1), flipped=extract(m, 6, 1),
                rid=extract(m, 4, 2), bid=extract(m, 2, 2), wlast=extract(m, 1, 1),
                rlast=m & 1, times=times)


def load(path):
    with path.open(encoding='ascii', newline='') as f:
        src = csv.reader(f)
        check(next(src) == ['n', 'value'], 'header')
        records = []
        for i, raw in src:
            e = unpack(raw)
            n = len(records)
            check(str(n) == i and (e['round'], e['r']) == divmod(n, 32), f'row {n}')
            records.append(e)
    check(len(records) == 1024, 'record count')
    return records


def inspect(rows):
    counts = Counter()
    masks = Counter()
    for start in range(0, len(rows), 32):
        rlist = rows[start:start + 32]
        # Sort by actual AR and AW times. Repeated burst-level fields must agree.
        slots = defaultdict(list)
        for e in rlist:
            slots[e['slot']].append(e)
        check(len(slots) == 8, 'slots')
        for beats in slots.values():
            check([x['beat'] for x in beats] == [0, 1, 2, 3], 'beat order')
            meta = ('id', 'ticket', 'ar', 'aw', 'b', 'bresp', 'cancelled', 'bank')
            check(all(x[k] == beats[0][k] for x in beats for k in meta), 'burst metadata')
            check(all(x['times'][k] == beats[0]['times'][k]
                      for x in beats for k in (0, 3, 4, 5)), 'burst times')
        aw = sorted((xs[0] for xs in slots.values()), key=lambda x: x['times'][0])
        ar = sorted(aw, key=lambda x: x['times'][5])
        b = sorted(aw, key=lambda x: x['times'][4])
        w = sorted(rlist, key=lambda x: x['times'][1])
        check([x['b'] for x in b] == list(range(8)), 'B rank')
        check([x['slot'] for x in w] == [a['slot'] for a in aw for _ in range(4)], 'W grouping')
        check([x['beat'] for x in w] == list(range(4))*8, 'W beat order')
        for channel, offset in ((aw, 0), (w, 1), (b, 4), (ar, 5), (rlist, 7)):
            ticks = [x['times'][offset] for x in channel]
            check(ticks == sorted(set(ticks)), 'channel ticks')
        drops = rlist[0]['drops']
        check(all(x['drops'] == drops for x in rlist), 'drops')
        check(sorted([x['ticket'] for x in aw] + drops) == list(range(5))+list(range(8,13)), 'ticket coverage')
        counts['dropped'] += len(drops)
        for tag in range(4):
            reads = [(a['slot'], k) for a in ar if a['id'] == tag for k in range(4)]
            replies = [(e['slot'], e['beat']) for e in rlist if e['rid'] == tag]
            check(len(reads) == 8 and reads == replies, 'per-ID R order')
            writes = [a['slot'] for a in aw if a['id'] == tag]
            check(len(writes) == 2 and writes == [x['slot'] for x in b if x['bid'] == tag], 'per-ID B order')
        for a, reply in zip(aw, b):
            counts['B_position_differs'] += a['slot'] != reply['slot']
            counts['late_mark'] += a['cancelled']
            counts['B_' + str(a['bresp'])] += 1
            a0, first = a['times'][:2]
            last = slots[a['slot']][-1]['times'][1]
            counts['W_first' if first < a0 else 'AW_first' if a0 < first else 'tie'] += 1
            counts['WLAST_before_AW'] += last < a0
        for n, e in enumerate(rlist):
            ta, tw, apply, present_b, tb, tar, present_r, tr = e['times']
            check(max(ta, tw) < apply < present_b <= tb < tar < present_r <= tr, 'timeline')
            check(e['bid'] == e['rid'] == e['id'], 'ID')
            check(e['wlast'] == e['rlast'] == (e['beat'] == 3), 'LAST')
            check(e['read'] ^ e['stored'] == e['flipped'], 'read data')
            counts['one_bit_change'] += e['read'] != e['stored']
            counts['R_' + str(e['rresp'])] += 1
            counts['R_position_differs'] += (ar[n//4]['slot'], n%4) != (e['slot'], e['beat'])
            if n:
                counts['adjacent_ID_changes'] += e['rid'] != rlist[n-1]['rid']
            masks[e['mask']] += 1
    return dict(counts=dict(counts), strobe_histogram=dict(sorted(masks.items())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('capture', type=Path)
    parser.add_argument('--row', type=int, choices=range(1024), metavar='N')
    args = parser.parse_args()
    values = load(args.capture)
    result = inspect(values)
    if args.row is not None:
        result['row'] = values[args.row]
    print(json.dumps(result, indent=2))
