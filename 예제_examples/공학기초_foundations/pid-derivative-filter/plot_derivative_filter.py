"""Draw the isolated derivative responses used in the article."""

from pathlib import Path

import matplotlib.pyplot as plt

from derivative_filter import FILTER_TIME, SAMPLE_PERIOD, examples, run


RAW = "#a52a4b"
FILTERED = "#056c79"
MEASUREMENT = "#284781"


def main() -> None:
    step, ramp, noise = examples()
    plot, (top, middle, bottom) = plt.subplots(3, figsize=(10.2, 7.7), constrained_layout=True)
    plot.suptitle("PID derivative path: reference step, real slope, sensor noise",
                  fontsize=15, fontweight="semibold")
    for ax in (top, middle, bottom):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#d8e2eb", linewidth=0.8)
        ax.set_ylabel("D output")

    def draw(ax, case, tau, weight, **style):
        response = run(case, tau=tau, weight=weight)
        time_ms = [i * SAMPLE_PERIOD * 1000 for i in range(len(response))]
        ax.plot(time_ms, response, linewidth=2.1, **style)

    top.set_title("A 1-unit reference step at 50 ms, measurement held constant", loc="left", pad=10)
    draw(top, step, 0.0, 1.0, color=RAW, label="Error, raw")
    draw(top, step, FILTER_TIME, 1.0, color=FILTERED, label="Error, filtered")
    draw(top, step, FILTER_TIME, 0.0, color=MEASUREMENT, linestyle="--",
         label="Measurement, filtered")
    top.set_xlim(0, 260)
    top.set_ylim(-0.12, 2.3)
    top.legend(loc="upper right", ncol=1, fontsize=8.5)
    top.annotate("+2.0", (50, 2), (72, 1.7), color=RAW)
    top.annotate("+0.4", (50, 0.4), (56, 0.64), color=FILTERED)

    middle.set_title("Measured value starts rising at 0.5 unit/s", loc="left", pad=10)
    draw(middle, ramp, 0.0, 0.0, color=RAW, label="Measurement, raw")
    draw(middle, ramp, FILTER_TIME, 0.0, color=FILTERED, label="Measurement, filtered")
    middle.set_xlim(0, 260)
    middle.set_ylim(-0.011, 0.001)
    middle.legend(loc="upper right", fontsize=8.5)

    bottom.set_title("Measurement alternates by ±0.02 unit, near steady state", loc="left", pad=10)
    draw(bottom, noise, 0.0, 0.0, color=RAW)
    draw(bottom, noise, FILTER_TIME, 0.0, color=FILTERED)
    bottom.set_xlim(605, 695)
    bottom.set_xticks(range(610, 700, 10))
    bottom.set_ylim(-0.099, 0.099)
    bottom.set_yticks([-0.08, 0, 0.08])
    bottom.set_xlabel("Time (ms), sampled every 10 ms")
    output = Path(__file__).with_name("pid-derivative-filter.png")
    plot.savefig(output, dpi=170, facecolor="white")


if __name__ == "__main__":
    main()
