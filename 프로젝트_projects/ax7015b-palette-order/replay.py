"""Offline reference for an RGB lookup and a whole-table exchange."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

def require(value, message):
    if not value:
        raise ValueError(message)

def blend(a, b, weight):
    # Each colour component is an 8-bit unsigned integer.
    out = 0
    for shift in (16, 8, 0):
        left = (a >> shift) & 255
        right = (b >> shift) & 255
        component = (left * (256 - weight) + right * weight) // 256
        out = (out << 8) | component
    return out

def frame(tag, first, second):
    total = 0
    rolling = int.from_bytes(b'tile', 'big')
    center = bytearray()
    for y in range(720):
        for x in range(1280):
            red = (x % 256) ^ ((tag % 8) * 32 + tag // 8) ^ ((y % 32) * 8 + x // 256)
            green = (y + tag + 16 * x) % 256
            blue = tag ^ ((y % 4) * 64 + x % 64)
            pixel = blend(first[red], second[green], blue)
            total = (total + pixel) % (1 << 32)
            mixed = rolling ^ pixel
            rolling = (((mixed << 5) | (mixed >> 27)) + 2654435769) % (1 << 32)
            if 608 <= x < 640 and 352 <= y < 384:
                center.extend(pixel.to_bytes(3, 'big'))
    require(len(center) == 3072, 'sample count')
    return {'sum32': f'{total:08x}', 'rotate': f'{rolling:08x}',
            'roi_sha256': hashlib.sha256(center).hexdigest()}, center

def main():
    observations = json.loads((HERE / 'observations.json').read_bytes())
    expected = [('earlier hardware', 'AA', 86), ('simulation', 'AB', 86),
                ('simulation', 'BA', 86), ('ordered hardware', 'AB', 85),
                ('RAM handshake hardware', 'AB', 84)]
    require([(c['origin'], c['order'], c['tag']) for c in observations] == expected,
            'all three hardware observations and both simulations are required')
    a = [int(x, 16) for x in (HERE / 'colors.txt').read_text().splitlines()]
    b = a[128:] + a[:128]
    require(len(a) == 256 and all(x != y for x, y in zip(a, b)), 'palette')
    tables = {'A': a, 'B': b}
    cache = {}
    def compute(tag, order):
        if (tag, order) not in cache:
            cache[tag, order] = frame(tag, tables[order[0]], tables[order[1]])
        return cache[tag, order]
    for case in observations:
        result, center = compute(case['tag'], case['order'])
        require(result == case['checks'], case['origin'])
        print(case['origin'], case['order'], case['tag'], result['sum32'], result['rotate'])
    original, _ = compute(86, 'AA')
    reversed_case, _ = compute(86, 'BA')
    require(original['sum32'] == reversed_case['sum32'], 'expected equal sum')
    require(original['rotate'] != reversed_case['rotate'], 'rolling check')
    for tag in sorted({r['tag'] for r in observations}):
        left, x = compute(tag, 'AB')
        right, y = compute(tag, 'BA')
        changed = sum(x[i:i+3] != y[i:i+3] for i in range(0, len(x), 3))
        require(changed > 0 and left != right, 'missed exchange')
        print('Modeled central pixel differences for tag', tag, changed, '/ 1024')

if __name__ == '__main__':
    main()
