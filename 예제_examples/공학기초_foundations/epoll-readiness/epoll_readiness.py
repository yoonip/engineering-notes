"""Compare readiness and EOF on an anonymous pipe owned by this process."""

import argparse
from contextlib import contextmanager
import os
import select


class LocalPipe:
    def __init__(self, reader, writer):
        self.reader = reader
        self.writer = writer

    def write(self, data):
        if os.write(self.writer.fileno(), data) != len(data):
            raise RuntimeError("fixture write was incomplete")

    def read(self, size):
        return os.read(self.reader.fileno(), size)

    def close_writer(self):
        self.writer.close()


@contextmanager
def new_pipe():
    read_fd, write_fd = os.pipe()
    with os.fdopen(read_fd, "rb", buffering=0) as reader, os.fdopen(write_fd, "wb", buffering=0) as writer:
        os.set_blocking(read_fd, False)
        yield LocalPipe(reader, writer)


@contextmanager
def epoll_pipe(edge):
    with new_pipe() as pipe, select.epoll() as watcher:
        flags = select.EPOLLIN | (select.EPOLLET if edge else 0)
        watcher.register(pipe.reader.fileno(), flags)

        def events():
            reported = watcher.poll(0, 1)
            if not reported:
                return ()
            _, mask = reported[0]
            return tuple(name for flag, name in (
                (select.EPOLLIN, "IN"),
                (select.EPOLLHUP, "HUP"),
                (select.EPOLLERR, "ERR"),
            ) if mask & flag)

        yield pipe, events


class PipeModel:
    """Only the state changes needed by the fixed teaching scenarios."""

    def __init__(self, edge):
        self.edge = edge
        self.buffer = b""
        self.writer_open = True
        self.notification = False

    def write(self, data):
        self.buffer += data
        self.notification = True

    def read(self, size):
        if self.buffer:
            result, self.buffer = self.buffer[:size], self.buffer[size:]
            return result
        if self.writer_open:
            raise BlockingIOError
        return b""

    def close_writer(self):
        self.writer_open = False
        self.notification = True

    def events(self):
        if self.edge and not self.notification:
            return ()
        self.notification = False
        return (("IN",) if self.buffer else ()) + (() if self.writer_open else ("HUP",))


@contextmanager
def simulated_pipe(edge):
    pipe = PipeModel(edge)
    yield pipe, pipe.events


def drain(read_chunk, size=2):
    chunks = []
    while True:
        try:
            chunk = read_chunk(size)
        except BlockingIOError:
            return chunks, "EAGAIN"
        if chunk == b"":
            return chunks, "EOF"
        chunks.append(chunk)


def expect(label, expected, actual):
    if actual != expected:
        raise RuntimeError(f"{label}: expected {expected!r}, got {actual!r}")
    print(f"{label}: {actual!r}")


def partial_read_case(factory, edge, label, expected_repeat):
    with factory(edge) as (pipe, events):
        pipe.write(b"ABC")
        first = events()
        prefix = pipe.read(1)
        repeated = events()
        # The direct read below is a diagnostic probe, even if no event came.
        tail = drain(pipe.read)
        expect(label, (("IN",), b"A", expected_repeat, ([b"BC"], "EAGAIN"), ()),
               (first, prefix, repeated, tail, events()))


def run_readiness_cases(factory):
    partial_read_case(factory, False, "LT partial/readiness", ("IN",))
    partial_read_case(factory, True, "ET partial/readiness", ())
    with factory(True) as (pipe, events):
        pipe.write(b"ABC")
        first = (events(), drain(pipe.read), events())
        pipe.write(b"DE")
        second = (events(), drain(pipe.read), events())
        expect("ET drain, then new write",
               ((("IN",), ([b"AB", b"C"], "EAGAIN"), ()), (("IN",), ([b"DE"], "EAGAIN"), ())),
               (first, second))
    with factory(True) as (pipe, events):
        pipe.write(b"XYZ")
        pipe.close_writer()
        expect("ET close with unread bytes", (("IN", "HUP"), ([b"XY", b"Z"], "EOF")),
               (events(), drain(pipe.read)))


def run_local_pipe_case():
    with new_pipe() as pipe:
        before = drain(pipe.read)
        pipe.write(b"XYZ")
        pipe.close_writer()
        expect("OS pipe only, without readiness wait", (([], "EAGAIN"), ([b"XY", b"Z"], "EOF")),
               (before, drain(pipe.read)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="store_true", help="use a readiness model and a real local pipe check")
    args = parser.parse_args()
    if not args.model and not hasattr(select, "epoll"):
        parser.error("the kernel examples require Linux epoll, or use --model")
    if args.model:
        print("Readiness backend: synthetic")
        run_readiness_cases(simulated_pipe)
        run_local_pipe_case()
        print("PASS: 4 modeled readiness cases + 1 real OS pipe case")
    else:
        print("Readiness backend: Linux epoll")
        run_readiness_cases(epoll_pipe)
        print("PASS: 4 Linux epoll cases")


if __name__ == "__main__":
    main()
