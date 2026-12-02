"""Check synthetic boot markers. No hardware interfaces are used."""

import argparse
import hashlib
import json
from pathlib import Path


STEPS = ("reset_release", "onchip_enter", "train_start", "train_done", "probe_pass", "handoff_call", "next_enter")
FAILURE_MARKERS = {
    "train_done": ("train_fail", "training_failed"),
    "probe_pass": ("probe_fail", "probe_failed"),
}
PLOT_CASES = ("normal", "training_stalled", "handoff_marker_missing", "handoff_partial_capture")


def classify(capture, limits):
    """Return a verdict, the first affected milestone, and its relevant time."""
    events = capture["events"]
    end = capture["capture_end_ms"]
    if any(not 0 <= time <= end for time in events.values()):
        raise ValueError(f'{capture["name"]}: event outside capture')
    if "debug_reset" in events:
        return "debug_perturbed", None, events["debug_reset"]
    if capture["coverage"] == "gap":
        return "ambiguous_coverage_gap", None, None
    if capture["coverage"] != "continuous" or events.get("reset_release") != 0:
        raise ValueError(f'{capture["name"]}: require known coverage and time zero at reset')
    previous = events["reset_release"]
    for step, budget in zip(STEPS[1:], limits, strict=True):
        deadline = previous + budget
        time = events.get(step)
        failure = FAILURE_MARKERS.get(step)
        if failure and failure[0] in events:
            failed_at = events[failure[0]]
            if time is not None or failed_at < previous:
                raise ValueError(f'{capture["name"]}: ambiguous failure order for {step}')
            if failed_at > deadline:
                return "milestone_late", step, deadline
            return failure[1], step, failed_at
        if time is None:
            verdict = "milestone_missing" if end >= deadline else "insufficient_capture"
            return verdict, step, deadline
        if time < previous:
            raise ValueError(f'{capture["name"]}: wrong event order for {step}')
        if time > deadline:
            return "milestone_late", step, deadline
        previous = time
    return "complete", None, None


def make_plot(captures, results, destination):
    from matplotlib import pyplot as plt

    by_name = {capture["name"]: capture for capture in captures}
    panels = (
        "A  Normal startup",
        "B  Training stalls",
        "C  Next-stage marker absent",
        "D  Capture ends early",
    )
    rows = ("SRAM entered", "DDR training span", "DDR probe passed", "Handoff called", "Next stage entered")
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 6.6), dpi=150)
    fig.patch.set_facecolor("#f0f4f9")
    for ax, name, label in zip(axes.flat, PLOT_CASES, panels, strict=True):
        capture = by_name[name]
        end = capture["capture_end_ms"]
        events = capture["events"]
        verdict, _, deadline = results[name]
        ax.set_title(label, loc="left", fontweight="bold", fontsize=12, pad=8)
        ax.set_facecolor("#ffffff")
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#dde4ef", linewidth=0.7)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for y in range(5):
            ax.hlines(y, 0, end, colors="#7391b2", linewidth=1.2)
        if end < 125:
            ax.axvspan(end, 125, color="#bec9d5", alpha=0.5, zorder=0)
        if deadline is not None:
            color = "#983a29" if verdict == "milestone_missing" else "#535d71"
            ax.axvline(deadline, color=color, linewidth=1.25, linestyle="--")
            ax.text(deadline + 1.5, 4.62, f"{deadline} ms", color=color, fontsize=9)
        for row, event in enumerate(("onchip_enter", "train_start", "probe_pass", "handoff_call", "next_enter")):
            if event not in events:
                continue
            start = events[event]
            if event == "train_start":
                stop = events.get("train_done", end)
                xs, ys = (start, start, stop), (row, row + 0.34, row + 0.34)
                if "train_done" in events:
                    xs += (stop,)
                    ys += (row,)
                ax.plot(xs, ys, color="#164b75", linewidth=2.3)
            else:
                ax.plot([start, start, start + 3, start + 3], [row, row + 0.34, row + 0.34, row], color="#164b75", linewidth=2.3)
        ax.set(xlim=(-1, 126), ylim=(4.95, -0.65), yticks=range(5), yticklabels=rows, xticks=(0, 25, 50, 75, 100, 125))
        ax.tick_params(length=0, labelsize=9, colors="#31445e")
        ax.set_xlabel("Elapsed time from reset release (ms)", loc="right", fontsize=9, color="#31445e")
    fig.subplots_adjust(left=0.15, right=0.97, top=0.84, bottom=0.11, wspace=0.58, hspace=0.63)
    fig.text(0.15, 0.94, "From on-chip SRAM to the next boot stage", fontsize=18, weight="bold", color="#172d42")
    fig.text(0.15, 0.895, "SYNTHETIC BOOT MARKERS    |    Dashed: stage deadline    |    Shaded: outside capture", fontsize=10, color="#31445e")
    fig.savefig(destination, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", type=Path, help="optional destination for the synthetic timing plot")
    args = parser.parse_args()
    source = Path(__file__).with_name("captures.json").read_bytes()
    fixture = json.loads(source)
    captures = fixture["captures"]
    results = {}
    for capture in captures:
        name = capture["name"]
        result = classify(capture, fixture["limits_ms"])
        if result != tuple(capture["expected"]):
            raise SystemExit(f"{name}: expected {capture['expected']}, got {result}")
        results[name] = result
        verdict, step, at = result
        detail = capture.get("first_phy_error")
        suffix = f" {'/'.join(detail.values())} ({capture['profile']})" if detail else ""
        print(f"{name}: {verdict} [{step or '-'} @ {at if at is not None else '-'} ms]{suffix}")
    print(f"PASS {len(results)}/{len(captures)} synthetic captures")
    print(f"Fixture SHA-256: {hashlib.sha256(source).hexdigest()}")
    if args.plot:
        make_plot(captures, results, args.plot)


if __name__ == "__main__":
    main()
