"""Independent saved snapshots for offline analysis; no hardware access."""
import argparse
from pathlib import Path
import struct

def fixture() -> bytearray:
    b = bytearray(4096)
    def w(offset, value):
        struct.pack_into("<H", b, offset, value)
    def d(offset, value):
        struct.pack_into("<I", b, offset, value)
    w(0, 0x1234)
    w(2, 0x5678)
    w(4, 6)
    w(6, 0x10)
    d(8, 0x02000001)
    d(0x10, 0x8000000c)
    d(0x14, 1)
    b[0x34] = 0x40
    b[0x40] = 0x10
    w(0x42, 2)
    d(0x4c, 4 | (8 << 4))
    w(0x52, 3 | (4 << 4))
    d(0x100, 1 | (2 << 16))
    return b

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=False)
    good = fixture()
    changed = bytearray(good)
    struct.pack_into("<H", changed, 0x52, 2 | (2 << 4))
    struct.pack_into("<I", changed, 0x110, 0x40)
    for name, data in (("before", good), ("after-good", good), ("after-bad", changed),
                       ("after-partial", good[:256])):
        (args.directory / (name + ".bin")).write_bytes(data)

if __name__ == "__main__":
    main()
