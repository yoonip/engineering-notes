"""Compare actual readelf PT_LOAD rows against the Rust inspector output."""
import subprocess
import sys

def run(*args):
    return subprocess.check_output(args, text=True)

def parse_readelf(text):
    out = []
    for line in text.splitlines():
        fields = line.split()
        if not fields or fields[0] != "LOAD":
            continue
        numbers = [int(x, 16) for x in fields[1:6]]
        flags = "".join(fields[6:-1])
        mask = sum(value for char, value in [("R", 4), ("W", 2), ("E", 1)] if char in flags)
        out.append(tuple(numbers + [mask, int(fields[-1], 16)]))
    return out

def main():
    binary, image = sys.argv[1:]
    actual = run(binary, "elf-check", image)
    expected = parse_readelf(run("readelf", "-lW", image))
    rows = [tuple(int(x, 16) for x in line.split()[1:]) for line in actual.splitlines() if line.startswith("LOAD ")]
    assert expected and rows == expected, (rows, expected)
    print(actual, end="")
    print("READELF_LOAD_ROWS_MATCH", len(rows))

if __name__ == "__main__":
    main()
