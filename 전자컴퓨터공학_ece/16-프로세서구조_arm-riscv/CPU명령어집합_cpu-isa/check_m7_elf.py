#!/usr/bin/env python3
"""Verify the synthetic M7 demo ELF, not an arbitrary ELF parser or board image."""
import json
import struct
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_bytes()
assert raw[:7] == b'\x7fELF\x01\x01\x01', 'expected ELF32 little-endian v1'
h = struct.unpack_from('<HHIIIIIHHHHHH', raw, 16)
etype, machine, _, entry, phoff, shoff, _, _, phentsize, phnum, shentsize, shnum, shstrndx = h
assert etype == 2 and machine == 40 and phentsize == 32 and shentsize == 40
sections = [struct.unpack_from('<10I', raw, shoff + i*shentsize) for i in range(shnum)]
strings = sections[shstrndx]
names = raw[strings[4]:strings[4]+strings[5]]
def name_at(s, i):
    return s[i:s.index(b'\0', i)].decode('ascii')
byname = {name_at(names, x[0]): x for x in sections}
def contents(sec):
    return raw[sec[4]:sec[4]+sec[5]]
syms = byname['.symtab']
strtab = contents(sections[syms[6]])
assert syms[9] == 16
symbols = {}
for i in range(0, syms[5], syms[9]):
    n, value, size, info, other, shndx = struct.unpack_from('<IIIBBH', raw, syms[4]+i)
    symbols[name_at(strtab, n)] = value
ph = [struct.unpack_from('<8I', raw, phoff+i*phentsize) for i in range(phnum)]
vec, dat, bss = (byname[k] for k in ('.isr_vector','.data','.bss'))
msp, reset = struct.unpack('<II', contents(vec))
load = [p for p in ph if p[0] == 1 and p[2] == dat[3]]
assert len(load) == 1
checks = {
    'vector_base_and_size': vec[3] == 0x10000000 and vec[5] == 8,
    'initial_msp': msp == symbols['__stack_top'] == 0x20002000 and msp % 8 == 0,
    'thumb_entry': reset == entry == symbols['reset_handler'] and bool(entry & 1),
    'entry_in_text': byname['.text'][3] <= (entry & ~1) < byname['.text'][3]+byname['.text'][5],
    'data_vma': dat[3] == symbols['__data_start'] == symbols['initialized'] == 0x20000000,
    'data_lma': load[0][3] == symbols['__data_load'] and 0x10000000 <= load[0][3] < 0x10004000,
    'data_payload': dat[5] == 4 and contents(dat) == b'\x78\x56\x34\x12',
    'data_bounds': symbols['__data_end']-symbols['__data_start'] == 4,
    'bss_nobits': bss[1] == 8 and bss[5] == 4,
    'bss_bounds': bss[3] == symbols['result'] == symbols['__bss_start'] and symbols['__bss_end']-symbols['__bss_start'] == 4,
    'stack_reservation': symbols['__bss_end']+512 <= msp,
    'word_aligned_copy_ranges': all(symbols[n] % 4 == 0 for n in ['__data_load','__data_start','__data_end','__bss_start','__bss_end']),
}
print(json.dumps({'checks': checks, 'passed': sum(checks.values()), 'entry': hex(entry), 'data_lma': hex(load[0][3]), 'data_vma': hex(dat[3]), 'bss_vma': hex(bss[3]), 'scope':'synthetic ELF structure only; no execution'}, indent=2))
assert all(checks.values())
