"""Reconstruct hardware cycle counts without input vectors or proprietary tools."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GROUPS = ('keygen', 'encap', 'decap', 'dk_check', 'ek_check', 'decap_from_seed')
COUNTS = (25, 50, 37, 20, 20, 15)
PAGES = (5, 71, 7, 1, 1, 7)
FORWARD = (6, 3, 6, 0, 0, 12)
INVERSE = (0, 4, 5, 0, 0, 5)
PRODUCTS = (9, 12, 15, 0, 0, 24)
FIXED_PERMUTATIONS = (34, 17, 26, 9, 0, 42)
MATRIX_POLYS = (9, 9, 9, 0, 0, 18)

def require(value, message):
    if not value:
        raise ValueError(message)

def model(group, misses, rounds):
    # Data-dependent matrix sampling is accounted for once at the end.
    load = lambda n: 3 + 3*n
    move = lambda n: 3 + 2*n
    compare = lambda n: 3 + 4*n
    encode = lambda d: 3 + 769 + 32*d
    decode = lambda d: 3 + 512 + 96*d

    def digest(n, rate=136, out=32):
        blocks = n // rate + 1
        return 3 + (2*rate + 51)*blocks + out

    forward = 3 + 896*7
    inverse = forward + 256*5
    product = 3 + 128*11
    vector = 3 + 256
    matrix = 3 + 2*168 + 256
    noise = digest(33, 136, 256)

    # Shared key generation cost, excluding the two output digests.
    keys = 2*load(32) + digest(33, 72, 64) + move(32)
    keys += 3*(noise + forward + encode(12))
    keys += 3*(noise + forward + 3*(matrix + product) + encode(12))
    keys += digest(1184)

    # Encryption also runs during decapsulation to check the ciphertext.
    encrypt = 3*(noise + forward)
    encrypt += 3*(vector + 3*(matrix + product) + inverse + noise + vector + encode(10))
    encrypt += vector + 3*(decode(12) + product)
    encrypt += inverse + noise + vector + decode(1) + vector + encode(4)

    decrypt = vector + 3*(decode(12) + decode(10) + forward + product)
    decrypt += inverse + decode(4) + vector + encode(1)
    receive = load(1088) + decrypt + move(32) + digest(64, 72, 64) + digest(1120)
    receive += encrypt + compare(1088) + 3*move(32) + digest(1088)
    fixed = (
        keys + digest(2400) + 2*move(32),
        load(1184) + load(32) + digest(1184) + digest(64, 72, 64)
        + encrypt + move(1088) + move(32),
        load(2400) + receive,
        load(2400) + digest(1184) + compare(32),
        load(1184) + 3*decode(12),
        keys + receive,
    )
    # One start and two end clocks. A permutation costs 51 control clocks.
    return 3 + fixed[group] + misses + 51*rounds

def verify(rows, expected):
    groups = [i for i, n in enumerate(COUNTS) for _ in range(n)]
    require(len(rows) == len(groups), 'case count')
    clock = 0
    counts = Counter()
    paths = Counter()
    for i, (case, row) in enumerate(zip(groups, rows)):
        name = GROUPS[case]
        require(int(row['order']) == i and row['operation'] == name, 'order')
        start, stop = int(row['start']), int(row['stop'])
        require(start == clock and stop >= start, 'continuity')
        misses = int(row['matrix_discards'])
        rounds = int(row['matrix_permutations'])
        n = MATRIX_POLYS[case]
        require(misses >= 0 and rounds >= 0, 'sign')
        require(0 <= 112*rounds - (256*n + misses) <= 111*n, 'matrix sampling')
        require(stop - start + 1 == model(case, misses, rounds), 'cycle count')
        clock = stop + 1
        paths[name, row['observed_path']] += 1
        counts['butterflies'] += 896*(FORWARD[case] + INVERSE[case])
        counts['base_products'] += 128*PRODUCTS[case]
        counts['discarded_matrix_samples'] += misses
        counts['keccak_f1600'] += FIXED_PERMUTATIONS[case] + rounds
        counts['checked_pages'] += PAGES[case]
    counts['cycles'] = clock
    for key, value in counts.items():
        require(expected[key] == value, key)
    for i, normal in enumerate((25, 50, 15, 10, 10, 10)):
        other = 'invalid' if i in (3, 4) else 'fallback'
        require(paths[GROUPS[i], 'normal'] == normal, 'normal path')
        require(paths[GROUPS[i], other] == COUNTS[i] - normal, 'exception path')
    return dict(counts)

def main():
    info = json.loads((ROOT / 'observed.json').read_bytes())
    path = ROOT / 'cycles.csv'
    require(hashlib.sha256(path.read_bytes()).hexdigest() == info['public_csv_sha256'], 'file digest')
    with path.open(encoding='ascii', newline='') as handle:
        rows = list(csv.DictReader(handle))
    result = verify(rows, info)
    # The normal-path calculation must reject each corrupted timing record.
    rejected = 0
    for i, row in enumerate(rows):
        changed = rows.copy()
        changed[i] = dict(row, stop=str(int(row['stop']) ^ 1))
        try:
            verify(changed, info)
        except ValueError as exc:
            require(str(exc) == 'cycle count', 'unexpected rejection reason')
            rejected += 1
    require(rejected == len(rows), 'missed mutation')
    print(json.dumps(dict(counters=result, modified_timestamps_rejected=rejected), indent=2))

if __name__ == '__main__':
    main()
