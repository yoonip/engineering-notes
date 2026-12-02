"""Draw the sampled wire values and late/early stop observations."""

from pathlib import Path

import matplotlib.pyplot as plt

from uart_sampling import CASES, receive, wire


def main() -> None:
    chosen = ("matched", "slow-late-next", "fast-quiet-corruption")
    cases = {case.label: case for case in CASES}
    fig, axes = plt.subplots(3, 1, figsize=(12.6, 7.4), sharex=True, layout="constrained")
    fig.suptitle("UART 8N1: Where the receiver actually samples",
                 x=0.052, ha="left", fontsize=19, fontweight="bold")

    for ax, name in zip(axes, chosen, strict=True):
        case = cases[name]
        result = receive(case)
        levels = wire(case)
        ax.axvspan(9, 10, color="#C9E6D9", alpha=0.71, zorder=0)
        ax.axvspan(10, 11, color="#E9EDF5", alpha=0.75, zorder=0)
        ax.step(range(12), levels[:12], where="post", color="#233A52", linewidth=2)
        for expected_cell, sample in enumerate(result.samples):
            inside = sample.wire_cell == expected_cell
            ax.scatter(float(sample.time), sample.value, color="#0B7555" if inside else "#BD372F",
                       marker="o" if inside else "x", s=36 if inside else 78, zorder=3)
        ax.set_title(f"{name}   |   RX/TX = {float(case.ratio):.3f}   |   "
                     f"0x{case.value:02X} → 0x{result.value:02X}   |   FE = {int(result.framing_error)}",
                     loc="left", fontsize=12)
        ax.set(ylim=(-0.40, 1.63), yticks=(0, 1), ylabel="RX pin")
        for edge in range(12):
            ax.axvline(edge, color="#B5C0CB", linewidth=.7, alpha=.62, zorder=0)

        wrong = [sample for i, sample in enumerate(result.samples) if sample.wire_cell != i]
        for offset, sample in enumerate(wrong):
            dy = 0.25 if sample.value else 0.36 + 0.18 * offset
            x = float(sample.time)
            ax.annotate(f"{sample.label} at {x:.3f}", (x, sample.value),
                        xytext=(x - .14, sample.value + dy), ha="right", va="bottom", fontsize=9,
                        color="#A82E24", arrowprops={"arrowstyle": "-", "color": "#A82E24"})

    for index, label in enumerate(("START", *(f"D{i}" for i in range(8)), "STOP", "NEXT START")):
        axes[0].text(index + .5, 1.29, label, ha="center", va="center", fontsize=9)
    axes[-1].set(xlim=(-.04, 11.02), xticks=tuple(range(12)),
                 xlabel="Elapsed time in transmitter bit periods")
    fig.savefig(Path(__file__).with_name("uart-bit-sampling.png"), dpi=160,
                facecolor="#FAFBFD")


if __name__ == "__main__":
    main()
