"""Independent Python fixture generator for the educational SVIM format."""
import argparse
from pathlib import Path
import struct
import zlib

def make_image(payload: bytes, load: int, entry: int) -> bytes:
    # First 28 bytes follow the little-endian format. Python zlib is the
    # independent checksum reference; do not reuse the Rust implementation.
    header = struct.pack("<4sB3xIIIII", b"SVIM", 1, load, entry,
                         len(payload), zlib.crc32(payload), 0)
    assert len(header) == 28
    return header + struct.pack("<I", zlib.crc32(header)) + payload

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    image = make_image(b"123456789", 0x1000, 0x1000)
    # Exclusive create prevents accidental overwrite of an existing file.
    with args.output.open("xb") as stream:
        stream.write(image)

if __name__ == "__main__":
    main()
