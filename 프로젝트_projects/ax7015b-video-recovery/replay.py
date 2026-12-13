"""Reconstruct each labeled frame and compare the captured timing and release decisions."""
from functools import lru_cache
from pathlib import Path
import csv

def check(ok, key):
    if not ok:
        raise ValueError(key)

def first(tag, y):
    return (tag << 16) + (((y & 255) ^ tag) << 8) + tag

@lru_cache(None)
def expected(tag, start, end):
    # Row y starts at the input raster coordinate, not at the count after a pause.
    total, state = 0, 0x7015b7a5
    for y in range(start, end):
        # Five copies of a 256-pixel pattern make a 1,280-pixel row.
        upper = first(tag, y) & 0xffff00
        row = [upper | ((tag+x) & 255) for x in range(256)]
        total += 5*sum(row)
        for word in row*5:
            state ^= word
            state = (((state << 5) | (state >> 27)) + 0x9e3779b9) & 0xffffffff
    return f'{total & 0xffffffff:08x}', f'{state:08x}'

def validate(rows):
    # Suppressed data-enable intervals have no individual active frame record.
    labels = [j for j in range(32) if j not in (11,12,18,19,20)]
    check([int(q['tag']) for q in rows] == labels, 'frame order')
    held, recovered, short = [], [], []
    published, digest, waiting = 255, '00000000', False
    for i, q in enumerate(rows):
        t = labels[i]
        after = labels[i+1] if i+1 < len(labels) else 32
        check(int(q['next']) == (255 if after == 32 else after), 'next tag')
        # The source clock continues throughout the intentional gaps.
        check(int(q['source_cycles']) == 1237500*(after-t), 'source timing')
        check(int(q['source_hs']) == 750*(after-t), 'source lines')
        check(int(q['source_vs']) == sum(j not in (4,5,18,19,20) for j in range(t,after)), 'source sync')
        check((q['source_sum'], q['source_fold']) == expected(t,0,720), 'source image')
        lines = int(q['lines'])
        missing = 720-lines
        check(0 <= missing <= 16 and int(q['pixels']) == 1280*lines, 'active area')
        heads = q['row_heads'].split()
        check(heads == [f'{first(t,y):06x}' for y in range(missing,missing+4)], 'first four rows')
        actual = q['sum'], q['fold']
        check(actual == expected(t,missing,720), 'received pixel pattern')
        if missing:
            short.append(t)
            # Compare a competing hypothesis: losing the same count of rows at the end.
            check(actual != expected(t,0,lines), 'tail loss has identical evidence')
            extra = int(rows[i-1]['cycles']) - int(rows[i-1]['source_cycles'])
            check(extra == missing*1650 == 1237500-int(q['cycles']), 'paired timing')
        # Require complete expected pixels and regular horizontal/vertical sync cadence.
        check(int(q['coord_errors']) == (1280*lines if missing else 0), 'alignment count')
        good = not missing and (int(q['cycles']),int(q['hs']),int(q['vs'])) == (1237500,750,1)
        check(int(q['release']) == good and int(q['reentry']) == (waiting and good), 'release')
        if good:
            if waiting:
                recovered.append(t)
            published, digest = t, q['fold']
        else:
            held.append(t)
        waiting = not good
        check((int(q['latest']),q['latest_fold']) == (published,digest), 'retained descriptor')
    return short, held, recovered

def main():
    with Path(__file__).with_name('frames.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    short, held, recovered = validate(rows)
    print('short',short)
    print('held',held)
    print('reentry',recovered)
    # Each mutation changes one retained 32-bit word in a separate copy.
    n = 0
    for i,row in enumerate(rows):
        altered = rows[:]
        altered[i] = dict(row,latest_fold=f"{int(row['latest_fold'],16)^1:08x}")
        try:
            validate(altered)
        except ValueError as error:
            check(str(error)=='retained descriptor','unexpected control failure')
            n += 1
        else:
            raise ValueError('corruption accepted')
    print(f'frames={len(rows)} released={len(rows)-len(held)} rejected_mutations={n}')

if __name__=='__main__':
    main()
