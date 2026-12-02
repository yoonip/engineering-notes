"""Plot independent halted comparisons at each tick of the receive model."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from i2s_dma_cache import COMPLETED_AT, HALF_FRAMES, REUSE_AT, mismatch, observe


def main() -> None:
    ticks = list(range(COMPLETED_AT, REUSE_AT + HALF_FRAMES + 1))
    snapshots = [observe(tick) for tick in ticks]
    target_primed = [observe(tick, prime="requested") for tick in ticks]
    fig, (ids, count) = plt.subplots(2, sharex=True, figsize=(9, 5.5), layout="constrained")
    fig.patch.set_facecolor("#f8fafc")
    ids.set_title("I²S DMA: stale reads and overwritten memory", loc="left", weight="bold")
    for axis in (ids, count):
        axis.axvspan(COMPLETED_AT, REUSE_AT, color="#e5f4ee")
        axis.axvspan(REUSE_AT, ticks[-1], color="#fff0e7")
        axis.axvline(REUSE_AT, color="#ad572b", lw=1.5, ls=":")
        axis.grid(axis="y", color="#cbd5df", lw=0.7, alpha=0.8)
        axis.spines[["top", "right"]].set_visible(False)

    ids.step(ticks, [s.ram[0] for s in snapshots], where="post", color="#005a60", lw=2.2,
             label="RAM and CPU after invalidation")
    ids.step(ticks, [s.cpu_before[0] for s in snapshots], where="post", color="#7c3e86",
             lw=1.9, ls="--", label="CPU before, previous A0 cached")
    ids.text(428, 565, "A2 can be read", color="#285a50", ha="center")
    ids.text(578, 565, "DMA can reuse A", color="#904422", ha="center")
    ids.set(ylabel="First frame ID", yticks=[0, 256, 512], ylim=(-38, 630))
    ids.legend(loc="lower right", frameon=True, framealpha=0.95, fontsize=9)

    count.step(ticks, [mismatch(s.cpu_after, s.expected) for s in snapshots],
               where="post", color="#005a60", lw=2.2, label="RAM and CPU after invalidation")
    count.step(ticks, [mismatch(s.cpu_before, s.expected) for s in target_primed],
               where="post", color="#40549b", lw=1.6, ls="--",
               label="CPU before, requested A2 cached")
    count.scatter([515], [3], color="#005a60", s=26, zorder=4)
    count.annotate("At t = 515: 3 frames already replaced", (515, 3), xytext=(529, 109),
                   color="#134b49", fontsize=9, arrowprops={"arrowstyle": "->", "color": "#134b49"})
    count.set(ylabel="Frames different\nfrom A2", yticks=[0, 32, 64, 96, 128],
              ylim=(-8, 141), xlabel="Stereo frame ticks (48 kHz)")
    count.set_xticks([384, 416, 448, 480, 512, 544, 576, 608, 640])
    count.legend(loc="upper left", frameon=True, framealpha=0.95, fontsize=9)
    count.set_xlim(COMPLETED_AT, ticks[-1])
    fig.savefig(Path(__file__).with_name("i2s-cache-vs-reuse.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
