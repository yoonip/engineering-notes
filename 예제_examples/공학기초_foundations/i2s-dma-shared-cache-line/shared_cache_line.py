"""Model write-back cache line sharing between an I2S RX buffer and CPU state."""

import argparse
import csv
import struct
import sys
from dataclasses import astuple, dataclass
from enum import Enum, auto


LINE_BYTES = 32
PCM = struct.Struct("<ii")
COUNTER = struct.Struct("<I")
BEFORE = (16, 17, 18)
RECEIVED = (256, 257, 258)


def encode(ids: tuple[int, ...]) -> bytes:
    return b"".join(PCM.pack(frame << 8, -(frame << 8)) for frame in ids)


@dataclass(frozen=True)
class Layout:
    pcm: int
    valid: int
    reserved: int
    counter: int

    def isolates_lines(self) -> bool:
        return (
            self.pcm % LINE_BYTES == 0
            and 0 < self.valid <= self.reserved
            and self.reserved % LINE_BYTES == 0
            and (self.counter + COUNTER.size <= self.pcm
                 or self.counter >= self.pcm + self.reserved)
        )


SHARED = Layout(pcm=0, valid=24, reserved=24, counter=24)
ISOLATED = Layout(pcm=0, valid=24, reserved=32, counter=32)


@dataclass
class CacheLine:
    data: bytearray
    dirty: bool = False


class Memory:
    def __init__(self, layout: Layout):
        self.ram = bytearray(2 * LINE_BYTES)
        self.lines: dict[int, CacheLine] = {}
        self.dma_write(layout.pcm, encode(BEFORE))
        self.dma_write(layout.counter, COUNTER.pack(7))

    def _check(self, start: int, size: int) -> None:
        if not (0 <= start <= start + size <= len(self.ram)):
            raise ValueError("access outside memory")

    def _line(self, start: int) -> CacheLine:
        if start not in self.lines:
            self.lines[start] = CacheLine(self.ram[start:start + LINE_BYTES])
        return self.lines[start]

    def cache_read(self, start: int, size: int) -> bytes:
        self._check(start, size)
        return bytes(
            self._line(addr // LINE_BYTES * LINE_BYTES).data[addr % LINE_BYTES]
            for addr in range(start, start + size)
        )

    def cache_write(self, start: int, data: bytes) -> None:
        self._check(start, len(data))
        for addr, value in enumerate(data, start=start):
            line = self._line(addr // LINE_BYTES * LINE_BYTES)
            line.data[addr % LINE_BYTES] = value
            line.dirty = True

    def dma_write(self, start: int, data: bytes) -> None:
        self._check(start, len(data))
        self.ram[start:start + len(data)] = data

    def maintain(self, start: int, size: int, *, writeback: bool) -> None:
        """Model a whole-line invalidate, optionally after full-line writeback."""
        self._check(start, size)
        if size == 0:
            return
        first = start // LINE_BYTES * LINE_BYTES
        stop = (start + size + LINE_BYTES - 1) // LINE_BYTES * LINE_BYTES
        for address in range(first, stop, LINE_BYTES):
            line = self.lines.pop(address, None)
            if line is not None and writeback and line.dirty:
                self.ram[address:address + LINE_BYTES] = line.data


class Owner(Enum):
    CPU = auto()
    DEVICE = auto()
    DONE = auto()


class ReceiveHalf:
    """Guard a line-isolated half until the simulated DMA has completed."""

    def __init__(self, memory: Memory, layout: Layout):
        if not layout.isolates_lines():
            raise ValueError("RX storage must own whole cache lines")
        self.memory = memory
        self.layout = layout
        self.owner = Owner.CPU
        self.received = False

    def _require(self, owner: Owner) -> None:
        if self.owner is not owner:
            raise RuntimeError(f"expected {owner.name}, have {self.owner.name}")

    def give_to_device(self) -> None:
        self._require(Owner.CPU)
        self.memory.maintain(self.layout.pcm, self.layout.reserved, writeback=True)
        self.owner = Owner.DEVICE
        self.received = False

    def fill(self, data: bytes) -> None:
        self._require(Owner.DEVICE)
        if self.received or len(data) != self.layout.valid:
            raise ValueError("expected one complete device transfer")
        self.memory.dma_write(self.layout.pcm, data)
        self.received = True

    def complete(self) -> None:
        self._require(Owner.DEVICE)
        if not self.received:
            raise RuntimeError("DMA has not filled the half")
        self.owner = Owner.DONE

    def acquire_for_cpu(self) -> None:
        self._require(Owner.DONE)
        self.memory.maintain(self.layout.pcm, self.layout.reserved, writeback=False)
        self.owner = Owner.CPU

    def read_pcm(self) -> bytes:
        self._require(Owner.CPU)
        return self.memory.cache_read(self.layout.pcm, self.layout.valid)


@dataclass(frozen=True)
class Trace:
    tick: int
    event: str
    owner: str
    pcm_ram: int
    counter_ram: int
    counter_cpu_visible: int
    pcm_cpu_read: int | None


MODES = ("shared-invalidate", "shared-writeback", "isolated-handoff", "isolated-early-read")


def observe(mode: str) -> list[Trace]:
    if mode not in MODES:
        raise ValueError(f"unsupported mode: {mode}")
    layout = SHARED if mode.startswith("shared") else ISOLATED
    mem = Memory(layout)
    fixed = mode == "isolated-handoff"
    half = ReceiveHalf(mem, layout) if fixed else None
    trace = []

    def record(event: str, owner: Owner, sample: int | None = None) -> None:
        address = layout.counter // LINE_BYTES * LINE_BYTES
        cache = mem.lines.get(address)
        counter = (COUNTER.unpack_from(cache.data, layout.counter - address)[0]
                   if cache is not None else COUNTER.unpack_from(mem.ram, layout.counter)[0])
        trace.append(Trace(len(trace), event, owner.name,
                           PCM.unpack_from(mem.ram, layout.pcm)[0] >> 8,
                           COUNTER.unpack_from(mem.ram, layout.counter)[0], counter, sample))

    record("init", Owner.CPU)
    if half:
        half.give_to_device()
    else:
        mem.maintain(layout.pcm, layout.valid, writeback=True)
    record("give", Owner.DEVICE)
    mem.cache_write(layout.counter, COUNTER.pack(9))
    if mode == "isolated-early-read":
        mem.cache_read(layout.pcm, layout.valid)
    record("counter-write", Owner.DEVICE)
    if half:
        half.fill(encode(RECEIVED))
    else:
        mem.dma_write(layout.pcm, encode(RECEIVED))
    record("dma-fill", Owner.DEVICE)
    if half:
        half.complete()
    record("dma-complete", Owner.DONE)
    if half:
        half.acquire_for_cpu()
    elif mode != "isolated-early-read":
        mem.maintain(layout.pcm, layout.valid, writeback=mode == "shared-writeback")
    record("acquire" if mode != "isolated-early-read" else "skip-sync", Owner.CPU)
    data = half.read_pcm() if half else mem.cache_read(layout.pcm, layout.valid)
    record("cpu-read", Owner.CPU, PCM.unpack_from(data)[0] >> 8)
    return trace


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", action="store_true", help="print every model event")
    args = parser.parse_args()
    if args.csv:
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(("mode", *Trace.__dataclass_fields__))
        for mode in MODES:
            for event in observe(mode):
                writer.writerow((mode, *astuple(event)))
    else:
        for mode in MODES:
            row = observe(mode)[-1]
            print(f"{mode:21} RAM_PCM={row.pcm_ram:3} CPU_PCM={row.pcm_cpu_read:3} "
                  f"RAM_COUNTER={row.counter_ram} CPU_COUNTER={row.counter_cpu_visible}")


if __name__ == "__main__":
    main()
