"""Plot the same synthetic noisy input against two comparator models."""

from pathlib import Path

import matplotlib.pyplot as plt

from comparator_hysteresis import INPUT_V, LOWER_V, REFERENCE_V, UPPER_V, schmitt


def main() -> None:
    times_ms = tuple(range(len(INPUT_V)))
    single = tuple(value < REFERENCE_V for value in INPUT_V)
    with_hysteresis = schmitt(INPUT_V, initial_high=True)

    figure, (iv, one, two) = plt.subplots(
        3, 1, figsize=(9.2, 5.55), sharex=True, layout="constrained",
        gridspec_kw={"height_ratios": (2.0, 1, 1)}
    )
    for axis in (iv, one, two):
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="x", linewidth=0.75, color="#dce3ea")
    iv.axhspan(LOWER_V, UPPER_V, color="#e4eef5")
    iv.axhline(REFERENCE_V, linestyle=":", linewidth=1, color="#9b682c")
    iv.step(times_ms, INPUT_V, where="post", color="#245b87", linewidth=1.6)
    iv.set_title("Synthetic input and threshold window", loc="left")
    iv.set_ylabel("Input (V)")
    iv.set_ylim(1.38, 1.87)
    iv.set_yticks((1.4, 1.5, LOWER_V, UPPER_V, 1.8), labels=("1.40", "1.50", "1.604", "1.696", "1.80"))
    iv.text(1, 1.71, "Shaded: hysteresis window", color="#485461", fontsize=9)
    iv.text(22, 1.84, "Center: 1.65 V", color="#9b682c", fontsize=9)
    for axis, levels, title, color in (
        (one, single, "Single threshold · 24 transitions", "#a34c35"),
        (two, with_hysteresis, "With hysteresis · 2 transitions", "#177663"),
    ):
        axis.step(times_ms, levels, where="post", color=color, linewidth=1.6)
        axis.set_ylim(-0.2, 1.2)
        axis.set_yticks((0, 1), ("LOW", "HIGH"))
        axis.set_title(title, loc="left", color=color, fontsize=11)
    two.set_xlabel("Time (ms) · Idealized decisions at 1 ms intervals")
    figure.savefig(Path(__file__).with_name("comparator-noise-trace.png"), dpi=160)
    plt.close(figure)


if __name__ == "__main__":
    main()
