"""Compile ELF objects and verify six combinations of section GC and archive extraction."""

import argparse
from contextlib import nullcontext
from pathlib import Path
import platform
import re
from struct import iter_unpack
import subprocess
import sys
from tempfile import TemporaryDirectory


SOURCE = Path(__file__).resolve().parent

# Independent ABI expectations: (entry ID, pointed-to symbol), plus two symbol checks.
CASES = (
    ("no_gc", False, False, False, False, ((11, "builtin_handler"),), True, False),
    ("gc_without_keep", True, False, False, False, (), False, False),
    ("gc_keep", True, True, False, False, ((11, "builtin_handler"),), False, False),
    ("keep_lazy_archive", True, True, True, False, ((11, "builtin_handler"),), False, False),
    ("keep_forced_archive", True, True, True, True,
     ((11, "builtin_handler"), (22, "addon_handler")), False, True),
    ("force_without_keep", True, False, True, True, (), False, True),
)


def run(args, workspace):
    result = subprocess.run(args, cwd=workspace, capture_output=True, text=True,
                            encoding="ascii", errors="replace", check=False)
    if result.returncode != 0:
        raise RuntimeError(f"{args[0]} failed ({result.returncode}):\n{result.stderr}")
    return result.stdout + result.stderr


def require(condition, message):
    if not condition:
        raise ValueError(message)


def symbols(readelf, file, workspace):
    listing = run([readelf, "-Ws", file], workspace)
    pattern = r"^\s*\d+:\s+([0-9a-fA-F]+)\s+\d+\s+\w+\s+\w+\s+\w+\s+(?!UND\b)\S+\s+(\S+)"
    return {name: int(value, 16) for value, name in re.findall(pattern, listing, re.M)}


def registry_bytes(readelf, file, workspace):
    sections = run([readelf, "-WS", file], workspace)
    match = re.search(r"\]\s+\.service_registry\s+PROGBITS\s+[0-9a-f]+\s+"
                      r"([0-9a-f]+)\s+([0-9a-f]+)", sections)
    if match is None:
        return b""
    offset, size = (int(group, 16) for group in match.groups())
    with (workspace / file).open("rb") as binary:
        binary.seek(offset)
        return binary.read(size)


def verify(workspace, args):
    cc = [args.zig, "cc", "-target", "x86_64-linux-none"] if args.zig else [args.cc]
    ld = [args.zig, "ld.lld"] if args.zig else [args.ld]
    link = ld + ["-m", "elf_x86_64", "--build-id=none"]
    print(run(cc + ["--version"], workspace).splitlines()[0])
    print(run(ld + ["--version"], workspace).splitlines()[0])

    for unit in ("builtin", "addon"):
        run(cc + ["-std=c11", "-O2", "-g0", "-ffreestanding", "-fno-pic", "-fno-pie", "-fno-lto",
                  "-fno-stack-protector", "-fno-asynchronous-unwind-tables", "-fno-unwind-tables",
                  "-ffunction-sections", "-fdata-sections", "-Wall", "-Wextra", "-Werror",
                  "-c", str(SOURCE / f"{unit}.c"), "-o", f"{unit}.o"], workspace)
    run([args.ar, "rcs", "libaddon.a", "addon.o"], workspace)

    obj = symbols(args.readelf, "builtin.o", workspace)
    require("builtin_entry" in obj and "unused_probe" in obj,
            "the object must contain the variables and functions marked used")
    require("unreferenced_entry" not in obj, "the compiler was expected to omit the unused record")
    print("object: builtin_entry=yes unreferenced_entry=no unused_probe=yes")

    kept_script = (SOURCE / "registry.ld").read_text(encoding="utf-8")
    keep_rule = "KEEP(*(SORT_BY_NAME(.service_registry.*)))"
    require(kept_script.count(keep_rule) == 1, "expected exactly one KEEP rule")
    for name, gc, keep, archive, force, expected, probe, addon in CASES:
        script = kept_script if keep else kept_script.replace(
            keep_rule, "*(SORT_BY_NAME(.service_registry.*))"
        )
        (workspace / f"{name}.ld").write_text(script, encoding="utf-8")
        flags = ["-T", f"{name}.ld", f"-Map={name}.map",
                 "--gc-sections" if gc else "--no-gc-sections", "--print-gc-sections"]
        if force:
            flags += ["-u", "addon_handler"]
        inputs = ["builtin.o", "libaddon.a"] if archive else ["builtin.o"]
        elf = f"{name}.elf"
        log = run(link + flags + inputs + ["-o", elf], workspace)
        (workspace / f"{name}.log").write_text(log, encoding="utf-8")

        sym = symbols(args.readelf, elf, workspace)
        data = registry_bytes(args.readelf, elf, workspace)
        require(sym["__registry_end"] - sym["__registry_begin"] == 16 * len(expected),
                f"{name}: incorrect bounds")
        require(len(data) == 16 * len(expected), f"{name}: incorrect section length")
        records = list(iter_unpack("<QQ", data))
        expected_records = [(tag, sym[symbol]) for tag, symbol in expected]
        require(records == expected_records, f"{name}: incorrect record ID or pointer")
        require(("builtin_handler" in sym) == any(tag == 11 for tag, _ in expected),
                f"{name}: builtin handler was not collected or retained as expected")
        require(("unused_probe" in sym) == probe, f"{name}: unexpected unused probe state")
        require(("addon_handler" in sym) == addon, f"{name}: unexpected addon handler state")
        if sys.platform == "linux" and platform.machine().lower() in {"amd64", "x86_64"}:
            status = subprocess.run([str(workspace / elf)], check=False, timeout=5).returncode
            require(status == len(expected), f"{name}: runtime count did not match")
        ids = ",".join(str(tag) for tag, _ in records) or "-"
        print(f"{name}: bytes={len(data):2} ids={ids:5} "
              f"unused_probe={int(probe)} addon_handler={int(addon)}")

    print(f"PASS {len(CASES)}/{len(CASES)} ELF link combinations")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cc", default="gcc", help="x86-64 ELF compiler")
    parser.add_argument("--ld", default="ld", help="GNU ld with elf_x86_64 support")
    parser.add_argument("--zig", help="path to Zig for Clang/LLD ELF cross-compilation")
    parser.add_argument("--ar", default="ar", help="GNU-compatible archive tool")
    parser.add_argument("--readelf", default="readelf", help="GNU readelf executable")
    parser.add_argument("--out", type=Path, help="create this directory to keep outputs")
    args = parser.parse_args()
    if args.out:
        args.out.mkdir()
    with nullcontext(args.out) if args.out else TemporaryDirectory(prefix="elf-section-gc-") as scratch:
        verify(Path(scratch).resolve(), args)


if __name__ == "__main__":
    main()
