"""Draw the two area calculations from the same labelled example."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from precision_recall import EXAMPLE, areas, threshold_points


def main() -> None:
    points = threshold_points(EXAMPLE)
    ap, trapezoid = areas(points)
    recall = [0.0] + [float(point.recall) for point in points]
    precision = [1.0] + [float(point.precision) for point in points]
    fig, ax = plt.subplots(figsize=(8.3, 4.7), layout="constrained")
    fig.patch.set_facecolor("#f8fafc")
    ax.set_facecolor("#ffffff")
    ax.fill_between(recall, precision, step="pre", color="#dceef0", zorder=1)
    ax.step(recall, precision, where="pre", color="#005e66", lw=2,
            label=f"AP steps = {float(ap):.3f}", zorder=3)
    ax.plot(recall, precision, "--", color="#a33b15", lw=1.85,
            label=f"Trapezoids = {float(trapezoid):.3f}", zorder=4)
    ax.scatter(recall[1:], precision[1:], color="#005e66", s=26, zorder=5)
    ax.axhline(precision[-1], color="#566578", lw=1.2, ls=":",
               label="Select all: precision = 3/8")
    for index, offset in enumerate(((5, 8), (7, -21), (-47, 10)), start=1):
        ax.annotate(f"Score ≥ {points[index - 1].threshold}",
                    (recall[index], precision[index]), textcoords="offset points",
                    xytext=offset, fontsize=9, color="#162b3a")
    ax.set(xlim=(-0.015, 1.03), ylim=(0, 1.11), xlabel="Recall", ylabel="Precision",
           xticks=[0, 1 / 3, 2 / 3, 1], xticklabels=["0", "1/3", "2/3", "1"])
    ax.set_title("One score threshold per tie group", loc="left", weight="bold", pad=12)
    ax.grid(color="#dfe6eb", linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)
    ax.legend(loc="lower left", frameon=True, framealpha=1)
    ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(Path(__file__).with_name("precision-recall.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
