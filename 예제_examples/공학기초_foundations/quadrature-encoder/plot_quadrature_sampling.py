"""Compare the ideal encoder trace and a deterministic three-edge undersample."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from quadrature_encoder import forward_fixture, trace_counts


def main() -> None:
    states = forward_fixture()
    ticks = range(len(states))
    sparse_ticks = range(0, len(states), 3)
    a = [2 + (state >> 1) for state in states]
    b = [state & 1 for state in states]

    figure, (waves, counts) = plt.subplots(
        2, 1, sharex=True, figsize=(9.5, 5.2), layout="constrained"
    )
    forward = "#14675e"
    reverse = "#a33a2b"

    waves.set_title("Same forward rotation, two sampling intervals", loc="left")
    waves.step(ticks, a, where="post", color="#1c4a70", linewidth=2.2)
    waves.step(ticks, b, where="post", color="#70488d", linewidth=2.2)
    for tick in sparse_ticks:
        waves.axvline(tick, color="#b76757", linewidth=0.9, linestyle="--", alpha=0.7)
        waves.text(tick, 3.35, f"{states[tick]:02b}", ha="center", color=reverse)
    waves.set(ylim=(-0.18, 3.78), yticks=[0, 1, 2, 3],
              yticklabels=["B = 0", "B = 1", "A = 0", "A = 1"])

    counts.axhline(0, color="#747b89", linewidth=0.8)
    counts.step(ticks, [value.x4 for value in trace_counts(states)], where="post",
                color=forward, linewidth=2.2, label="Observe every edge: +12")
    sparse = [value.x4 for value in trace_counts(states[::3])]
    counts.step(sparse_ticks, sparse, where="post", color=reverse, linewidth=2.2,
                label="Observe every third edge: -4")
    counts.scatter(sparse_ticks, sparse, color=reverse, s=23, zorder=3)
    counts.set(xlabel="Ideal edge index", ylabel="Decoded x4 count", xticks=list(ticks),
               xlim=(-0.38, 12.38), ylim=(-5.1, 13.0))
    counts.legend(loc="upper left")

    for axis in (waves, counts):
        axis.grid(axis="y", alpha=0.18)
        axis.spines[["top", "right"]].set_visible(False)
    figure.savefig(Path(__file__).with_name("quadrature-sampling.png"), dpi=155)
    plt.close(figure)


if __name__ == "__main__":
    main()
