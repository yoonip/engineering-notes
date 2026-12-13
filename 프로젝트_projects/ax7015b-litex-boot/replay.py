"""Replay a selected RAM test from two board boots, with no external dependencies."""
import json
from pathlib import Path
from zlib import crc32

U32 = (1 << 32) - 1

def layout(seed):
    # Recreate the 32-bit sequence in generation order.
    stream = []
    x = seed
    for _ in range(1024):
        x = (1664525*x + 1013904223) & U32
        stream.append(x)
    # The C application scatters logical word i to (613*i + 73) modulo 1024.
    # Walk physical addresses instead and invert that mapping.
    inverse = pow(613, -1, 1024)
    ram = []
    for address in range(1024):
        i = (address - 73) * inverse % 1024
        ram.append((stream[i] ^ (i * 0x13ce019f)) & U32)
    return ram

def fold(ram):
    state = 0xf17e5183
    for word in ram:
        # Rotate left by five, then include the next word.
        state = (((state << 5) | (state >> 27)) ^ word) & U32
    return state

def check(ok, field):
    if not ok:
        raise ValueError(field)

def trial(record):
    seed = int(record['seed'], 16)
    # The console filled 64 little-endian words with the same argument.
    check(crc32(seed.to_bytes(4, 'little') * 64) == int(record['fill_crc'], 16), 'fill')
    check(record['source_crc'] == record['destination_crc'], 'copy')
    check(record['scratch_reset'] == '12345678', 'reset')
    check(int(record['scratch_echo'], 16) == (seed ^ 0xa5c31f92), 'scratch')
    ram = layout(seed)
    check(sum(ram) & U32 == int(record['sum'], 16), 'sum')
    check(fold(ram) == int(record['rotate'], 16), 'order')
    check([f'{ram[67*j]:08x}' for j in range(16)] == record['samples'], 'samples')
    check(record['pending'] == [1, 0], 'timer')
    check(record['ram_errors'] == 0 and record['bus_errors'] == 0, 'counters')
    # Swap two words. Addition loses their order, whereas this specific fold changes.
    exchanged = ram[:]
    exchanged[0], exchanged[1] = exchanged[1], exchanged[0]
    check(sum(ram) == sum(exchanged) and fold(ram) != fold(exchanged), 'swap')
    return f'{fold(exchanged):08x}'

def main():
    records = json.loads(Path(__file__).with_name('samples.json').read_bytes())
    check(len(records) == 2 and records[0]['seed'] != records[1]['seed'], 'boots')
    rejected = 0
    for row in records:
        flipped = trial(row)
        print(f"seed={row['seed']} order={row['rotate']} swapped={flipped}")
        # In-memory negative controls leave the input file intact.
        for j in range(16):
            samples = row['samples'][:]
            samples[j] = f'{int(samples[j], 16) ^ 1:08x}'
            try:
                trial(dict(row, samples=samples))
            except ValueError as error:
                check(str(error) == 'samples', 'other failure')
                rejected += 1
            else:
                raise ValueError('corrupted sample accepted')
    print(f'boots={len(records)} samples={16 * len(records)} rejected={rejected}')

if __name__ == '__main__':
    main()
