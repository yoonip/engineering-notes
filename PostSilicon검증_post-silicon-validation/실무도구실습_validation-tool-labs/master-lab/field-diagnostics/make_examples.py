#!/usr/bin/env python3
"""Generate synthetic evidence; no physical device access or measurements."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out', type=Path)
    a = p.parse_args()
    out = a.out
    out.mkdir(parents=True, exist_ok=False)
    b = bytearray(256)
    b[0:4] = bytes.fromhex('ee102270')  # illustrative vendor/device IDs, not a live device
    b[6] = 0x10
    b[0x34] = 0x40
    b[0x40:0x44] = bytes([0x10, 0x60, 2, 0])
    b[0x4c:0x50] = (0x100022).to_bytes(4, 'little')
    b[0x52:0x54] = (0x2011).to_bytes(2, 'little')  # Gen1 x1, capability Gen2 x2
    b[0x60] = 5
    (out/'pci.bin').write_bytes(b)
    sha = hashlib.sha256(b'golden').hexdigest()
    examples = {
        'tlp.json': ['0x60000002', '0x123408ff', '0x1', '0x2000', '0x11111111', '0x22222222'],
        'boot.json': {'expected': ['FSBL', 'UBOOT', 'KERNEL', 'USERSPACE'],
                      'lines': ['0,STAGE,FSBL', '500,STAGE,UBOOT', '1000,ERROR,handoff failed']},
        'registers.json': {'spec': [{'name': 'STATUS', 'width': 32, 'mask': '0x3', 'expected': '0x1', 'read_safe': True},
                                    {'name': 'FIFO', 'width': 32, 'mask': '0xff', 'expected': 0, 'read_safe': False}],
                           'observed': {'STATUS': '0xf3'}},
        'coverage.json': {'required': ['BOOT-01', 'DMA-01', 'IRQ-01'],
                          'results': [{'id': 'BOOT-01', 'status': 'PASS'}, {'id': 'DMA-01', 'status': 'BLOCKED'}]},
        'dma.json': [dict(id='A', time_us=0, kind='submit', bytes=6, sha256=sha, deadline_us=10),
                     dict(id='B', time_us=1, kind='submit', bytes=6, sha256=sha, deadline_us=10),
                     dict(id='B', time_us=5, kind='complete', bytes=6, sha256=sha, device_status='OK'),
                     dict(id='A', time_us=12, kind='complete', bytes=5, sha256='0'*64, device_status='OK')]
    }
    for name, obj in examples.items():
        (out/name).write_text(json.dumps(obj, indent=2)+'\n', encoding='utf-8')
    print('Generated six SYNTHETIC evidence inputs:', out)


if __name__ == '__main__':
    main()
