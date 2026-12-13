"""Check the exported D018 handshakes and selected historical reports offline."""
from pathlib import Path
from hashlib import sha256
import csv
import json

ROOT = Path(__file__).resolve().parent


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(name):
    return json.loads((ROOT / "records" / name).read_text(encoding="utf-8"))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_trace(rows):
    expected = {"AW": [512], "W": list(range(518, 550)), "B": [551],
                "AR": [512], "R": list(range(514, 546))}
    require(len(rows) == 67, "accepted transfer count")
    for channel, samples in expected.items():
        events = [r for r in rows if r["channel"] == channel]
        require([int(r["sample"]) for r in events] == samples, channel + " samples")
        window = "c2h" if channel in ("AR", "R") else "h2c"
        require(all(r["window"] == window for r in events), "window label")
        if channel in ("R", "B"):
            require(all(int(r["resp"], 16) == 0 for r in events), "response error")
        if channel in ("W", "R"):
            require([r["last"] for r in events] == ["0"] * 31 + ["1"], "LAST")
        if channel == "W":
            require(all(int(r["strobe"], 16) == 255 for r in events), "WSTRB")

    def payload(channel):
        return b"".join(int(r["hex_data"], 16).to_bytes(8, "little")
                        for r in rows if r["channel"] == channel)

    tx, rx = payload("W"), payload("R")
    require(tx == rx and len(tx) == 256, "round-trip data mismatch")
    require(sha256(tx).hexdigest() ==
            "19ae3f8dd8f6f389f02be6603b3e455fdf31a76bccc591fd9be54553793b92e4",
            "reference pattern")
    return len(tx)


def main():
    path = ROOT / "records" / "accepted.csv"
    require(digest(path) == read("capture.json")["extracted_sha256"], "CSV digest")
    with path.open(encoding="ascii", newline="") as f:
        rows = list(csv.DictReader(f))
    print("ILA payload bytes matched:", check_trace(rows))
    mutant = [dict(r) for r in rows]
    word = next(r for r in mutant if r["channel"] == "R")
    word["hex_data"] = format(int(word["hex_data"], 16) ^ 1, "016x")
    try:
        check_trace(mutant)
    except ValueError as exc:
        require(str(exc) == "round-trip data mismatch", "unexpected rejection")
    else:
        raise ValueError("one-bit corruption went undetected")
    print("Negative control: one-bit copy rejected")
    cad = read("ram.json")
    require([r["reqp1839_displayed"] for r in cad] == [20, 1, 0], "routed warnings")
    require(cad[0]["limit_reached"], "report limit")
    for name, value in cad[-1]["sha256"].items():
        require(digest(ROOT / "ram" / name) == value, name)
    runs = read("stack.json")
    require([r["step"] for r in runs] == [38, 39, 40, 56], "build sequence")
    require([r["frame_warnings"] for r in runs] == [4, 0, 0, 0], "frame warnings")
    for r in runs:
        require((r["hardware_actions"], r["plan_valid"], r["plan_rejected"]) ==
                (0, 814, 49), "plan counts")
        if r["step"] in [38, 39]:
            file = ROOT / "plan" / ("step" + str(r["step"])) / "n3_plan.h"
            require(digest(file) == r["n3_plan_sha256"], "plan header")
    print("Report fields and published source digests OK. No hardware or build.")


if __name__ == "__main__":
    main()
