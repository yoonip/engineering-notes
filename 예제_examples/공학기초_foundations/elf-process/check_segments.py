"""ELF64 inspection fixture and address arithmetic. No target or kernel access."""

import argparse
import struct
from pathlib import Path


PAGE_SIZE = 0x1000
DATA_OFFSET = 0x2DD0
DATA_VADDR = 0x3DD0
DATA_FILESZ = 0x248
DATA_MEMSZ = 0x2230
PROGRAM_HEADERS = (
    # p_type, p_flags, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align
    (1, 4, 0, 0, 0, 0x300, 0x300, PAGE_SIZE),
    (1, 5, 0x1000, 0x1000, 0, 0x180, 0x180, PAGE_SIZE),
    (1, 6, DATA_OFFSET, DATA_VADDR, 0, DATA_FILESZ, DATA_MEMSZ, PAGE_SIZE),
    (0x6474E552, 4, DATA_OFFSET, DATA_VADDR, 0, 0x230, 0x230, 1),
)


def write_fixture(path):
    ident = bytes.fromhex("7f454c46020101000000000000000000")
    header = struct.pack("<16sHHIQQQIHHHHHH", ident, 3, 62, 1, 0, 64, 0, 0, 64, 56, len(PROGRAM_HEADERS), 0, 0, 0)
    entries = b"".join(struct.pack("<IIQQQQQQ", *entry) for entry in PROGRAM_HEADERS)
    image = bytearray(DATA_OFFSET + DATA_FILESZ)
    image[:len(header + entries)] = header + entries
    image[0x3008:0x300C] = b"DATA"
    with path.open("xb") as new_file:
        new_file.write(image)


def resolve(address, bias):
    delta = address - bias - DATA_VADDR
    if 0 <= delta < DATA_FILESZ:
        return ("file", DATA_OFFSET + delta)
    if DATA_FILESZ <= delta < DATA_MEMSZ:
        return ("zero_fill", None)
    return ("outside_segment", None)


def show_and_verify():
    # Independently supplied VMA start/offset and relative text position.
    text_vma_start = 0x555550001000
    text_vaddr = 0x1000
    bias = text_vma_start - text_vaddr
    data_vma = 0x555550003000
    data_map_offset = 0x2000
    data_bias = data_vma - (DATA_VADDR - DATA_OFFSET + data_map_offset)
    if (bias, data_bias) != (0x555550000000, 0x555550000000):
        raise ValueError("The text and data VMA must yield the same bias")
    if DATA_VADDR % PAGE_SIZE != DATA_OFFSET % PAGE_SIZE:
        raise ValueError("The PT_LOAD offsets do not share a page displacement")
    print(f"text and data load bias: {bias:#014x}")
    print(f"zero-fill length: {DATA_MEMSZ - DATA_FILESZ} bytes")

    cases = (
        (0x555550003DCF, ("outside_segment", None)),
        (0x555550003DD0, ("file", 0x2DD0)),
        (0x555550004008, ("file", 0x3008)),
        (0x555550004017, ("file", 0x3017)),
        (0x555550004018, ("zero_fill", None)),
        (0x555550005FFF, ("zero_fill", None)),
        (0x555550006000, ("outside_segment", None)),
    )
    for address, expected in cases:
        actual = resolve(address, bias)
        if actual != expected:
            raise ValueError(f"{address:#x}: expected {expected}, got {actual}")
        kind, offset = actual
        print(f"{address:#014x}  {kind}" + (f"  file offset {offset:#x}" if offset is not None else ""))
    print(f"PASS {len(cases)}/{len(cases)} address cases")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emit-elf", type=Path, help="create a new inspection-only ELF file")
    args = parser.parse_args()
    show_and_verify()
    if args.emit_elf:
        try:
            write_fixture(args.emit_elf)
        except FileExistsError:
            parser.error("the inspection ELF already exists; provide a new path")


if __name__ == "__main__":
    main()
