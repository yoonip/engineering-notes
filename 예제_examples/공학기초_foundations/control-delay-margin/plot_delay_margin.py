"""Plot model Bode response and phase headroom for different added delays."""

from pathlib import Path
import math

import matplotlib.pyplot as plt

from delay_margin import crossover_hz, delay_budget_s, loop_phase_deg, loop_response, phase_margin_deg


def main() -> None:
    hz = [10 ** (0.4 + 1.5 * i / 240) for i in range(241)]
    delays_ms = [i / 10 for i in range(201)]
    crossing = crossover_hz()
    fig = plt.figure(figsize=(11.6, 6.7), layout="constrained")
    grid = fig.add_gridspec(2, 2, width_ratios=(1.2, 1.0))
    magnitude = fig.add_subplot(grid[0, 0])
    phase = fig.add_subplot(grid[1, 0], sharex=magnitude)
    margin = fig.add_subplot(grid[:, 1])
    colors = ("#245b8a", "#ad561c", "#a42c52")
    fig.suptitle("A pure transport delay changes phase at the same gain crossover",
                 fontsize=15, fontweight="semibold")
    for ax in (magnitude, phase, margin):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.23)

    magnitude.semilogx(hz, [20 * math.log10(abs(loop_response(f, 0))) for f in hz],
                       color="#13776e", lw=2)
    magnitude.axhline(0, color="#6c7890", lw=1, ls="--")
    magnitude.axvline(crossing, color="#6c7890", lw=1, ls=":")
    magnitude.scatter(crossing, 0, color="#13776e", zorder=4)
    magnitude.set_ylabel("Loop magnitude (dB)")
    magnitude.set_title("Bode response")
    magnitude.tick_params(labelbottom=False)

    for delay_ms, color in zip((0, 12, 17), colors):
        phase.semilogx(hz, [loop_phase_deg(f, delay_ms / 1000) for f in hz],
                       color=color, lw=2, label=f"{delay_ms} ms")
    phase.axhline(-180, color="#6c7890", lw=1, ls="--")
    phase.axvline(crossing, color="#6c7890", lw=1, ls=":")
    phase.set(ylim=(-275, 4), xlabel="Frequency (Hz)", ylabel="Unwrapped phase (deg)")
    phase.annotate("20 Hz", (crossing, -180), xytext=(-8, -16),
                   textcoords="offset points", ha="right", fontsize=9)
    phase.legend(loc="lower left", fontsize=8, ncol=3)

    budget_ms = 1000 * delay_budget_s(45)
    critical_ms = 1000 * delay_budget_s(0)
    margin.axvspan(0, budget_ms, color="#e7f5ef", zorder=0)
    margin.axhline(45, color="#487768", lw=1.1, ls="--")
    margin.axhline(0, color="#6c7890", lw=1.1, ls="--")
    for x in (budget_ms, critical_ms):
        margin.axvline(x, color="#6c7890", lw=1, ls=":")
    margin.plot(delays_ms, [phase_margin_deg(d / 1000) for d in delays_ms],
                color="#245b8a", lw=2.3)
    for x, y, label, side, color in (
        (9, 55.2, "9 ms → 55.2°", "right", "#245b8a"),
        (12, 33.6, "12 ms → 33.6°", "left", "#ad561c"),
        (critical_ms, 0, "16.667 ms\nMarginal boundary", "right", "#66425a"),
    ):
        margin.scatter(x, y, color=color, zorder=4)
        offset_x = 10 if side == "left" else -10
        margin.annotate(label, (x, y), (offset_x, 8), textcoords="offset points",
                        ha=side, fontsize=9, color=color)
    margin.text(0.7, 47.6, "45° target", color="#487768", fontsize=9)
    margin.set(title="Crossover phase margin", xlabel="Added delay (ms)",
               ylabel="Remaining phase margin (deg)", xlim=(0, 20), ylim=(-27, 130))
    path = Path(__file__).with_name("control-delay-margin.png")
    fig.savefig(path, dpi=165, facecolor="white")


if __name__ == "__main__":
    main()
