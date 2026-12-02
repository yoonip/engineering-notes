"""Compile and run the skid-buffer lab and two intentional RTL mutations."""

import argparse
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
BENCH = "tb_rv_skid_buffer"


def change_once(text: str, before: str, after: str) -> str:
    if text.count(before) != 1:
        raise RuntimeError(f"expected exactly one mutation site: {before}")
    return text.replace(before, after, 1)


def simulate(work: Path, name: str, rtl: str, slots: int, vcd: Path | None = None):
    source = work / f"{name}.sv"
    source.write_text(rtl, encoding="utf-8")
    executable = work / f"{name}.vvp"
    subprocess.run(
        [
            "iverilog", "-g2012", "-Wall", "-s", BENCH,
            f"-P{BENCH}.SECOND_SLOT={slots - 1}", "-o", str(executable),
            str(source), str(HERE / f"{BENCH}.sv"),
        ],
        check=True, cwd=work,
    )
    arguments = ["vvp", str(executable)]
    if vcd is not None:
        arguments.append(f"+vcd={vcd}")
    return subprocess.run(
        arguments, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        cwd=work, timeout=30,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vcd", type=Path, help="save the two-slot waveform to a new file")
    args = parser.parse_args()
    for executable in ("iverilog", "vvp"):
        if shutil.which(executable) is None:
            parser.error(f"add {executable} to PATH before running the lab")
    vcd = args.vcd.resolve() if args.vcd is not None else None
    if vcd is not None and (vcd.exists() or not vcd.parent.is_dir()):
        parser.error("the waveform path must name a new file in an existing directory")

    rtl = (HERE / "rv_skid_buffer.sv").read_text(encoding="utf-8")
    cases = (
        ("one_slot", rtl, 1, None),
        ("two_slots", rtl, 2, None),
        (
            "drop_spill", change_once(rtl, "head <= spill;", "head <= '0;"),
            2, "output payload does not match queue head",
        ),
        (
            "ready_bypass",
            change_once(rtl, "assign s_ready = (used < CAPACITY);",
                        "assign s_ready = (used < CAPACITY) || m_ready;"),
            2, "input READY must depend only on current occupancy",
        ),
    )
    with TemporaryDirectory(prefix="rv-skid-") as directory:
        for name, variant, slots, expected_failure in cases:
            waveform = vcd if name == "two_slots" else None
            result = simulate(Path(directory), name, variant, slots, waveform)
            if expected_failure is None:
                result.check_returncode()
                lines = [
                    line for line in result.stdout.splitlines()
                    if "$finish called at" not in line
                ]
                print("\n".join(lines))
                if f"PASS skid buffer capacity={slots}" not in result.stdout:
                    raise RuntimeError(f"{name} did not finish its checks")
                if waveform is not None and (
                    not waveform.is_file() or waveform.stat().st_size == 0
                ):
                    raise RuntimeError("simulation did not write a waveform")
            else:
                last_lines = [line for line in result.stdout.splitlines() if "FATAL:" in line]
                if result.returncode == 0 or not any(
                    expected_failure in line for line in last_lines
                ):
                    raise RuntimeError(f"{name}: unexpected result\n{result.stdout}")
                detail = next(line for line in last_lines if expected_failure in line)
                print(f"DETECTED {name}: {detail.split(': ', 2)[-1]}")


if __name__ == "__main__":
    main()
