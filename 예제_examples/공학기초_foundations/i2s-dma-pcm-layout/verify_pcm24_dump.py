"""Check the C dump utility with byte layouts constructed by Python."""

import argparse
import csv
import random
import struct
import subprocess
import sys
import tempfile
from pathlib import Path


def make_bytes(layout, sample, padding):
    bits = sample % (1 << 24)
    if layout == "upper32-le":
        return struct.pack("<I", 256 * bits + padding)
    if layout == "lower32-le":
        return struct.pack("<I", bits + (1 << 24) * padding)
    if layout == "halfwords-le":
        high, low = divmod(bits, 256)
        return struct.pack("<HH", high, 256 * low + padding)
    return sample.to_bytes(3, "little", signed=True)


def read_frames(result):
    return [
        (int(row["frame"]), int(row["left"]), int(row["right"]))
        for row in csv.DictReader(result.stdout.splitlines())
    ]


def verify(executable):
    rng = random.Random(1729)
    limit = 1 << 23
    reference = [(limit - 1, -limit), (-1, 0), (0x12A5F0, -74566)]
    reference.extend(
        (rng.randrange(-limit, limit), rng.randrange(-limit, limit)) for _ in range(1022)
    )
    expected = [(index, left, right) for index, (left, right) in enumerate(reference)]
    wire_decoder = Path(__file__).resolve().parent.with_name("i2s-word-alignment") / "i2s_decode.py"
    wire = subprocess.run(
        [sys.executable, "-B", str(wire_decoder)], capture_output=True, text=True, check=True
    )
    if read_frames(wire) != expected[:2]:
        raise AssertionError("I2S wire fixture differs from the first two reference frames")
    print("PASS I2S wire fixture: signed limits and zero match the memory references")

    with tempfile.TemporaryDirectory() as folder:
        dump = Path(folder) / "capture.bin"
        for layout in ("upper32-le", "lower32-le", "packed-le", "halfwords-le"):
            data = b"".join(
                make_bytes(layout, sample, rng.randrange(256))
                for frame in reference for sample in frame
            )
            command = [str(executable), layout, str(dump)]
            dump.write_bytes(data)
            output = subprocess.run(command, capture_output=True, text=True, check=True)
            actual = read_frames(output)
            if actual != expected:
                raise AssertionError(f"{layout}: decoded frames differ from the reference")
            dump.write_bytes(data + b"\x00")
            partial = subprocess.run(command, capture_output=True, text=True, check=False)
            if partial.returncode == 0 or "ends between stereo frames" not in partial.stderr:
                raise AssertionError(f"{layout}: the trailing byte was not rejected")
            dump.write_bytes(b"")
            empty = subprocess.run(command, capture_output=True, text=True, check=True)
            if empty.stdout.splitlines() != ["frame,left,right"]:
                raise AssertionError(f"{layout}: empty input had an unexpected result")
            print(f"PASS {layout}: {len(actual)} frames, trailing byte, and empty input")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    verify(parser.parse_args().executable.resolve())
