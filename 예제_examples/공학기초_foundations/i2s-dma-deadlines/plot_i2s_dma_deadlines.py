"""Render the two-bank lifetime and count wrong frames in an old A view."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from i2s_dma_deadlines import HALF_FRAMES, ReceiveRing, frame_ids


def main() -> None:
    size = HALF_FRAMES
    ring = ReceiveRing(size)
    (notice,) = ring.advance_to(size)
    alias = ring.borrow_unsafe(notice)
    owned = bytes(alias)
    expected = list(range(size))
    ticks = range(size, 3 * size + 1)
    borrowed_errors = []
    owned_errors = []
    for tick in ticks:
        ring.advance_to(tick)
        borrowed_errors.append(sum(a != b for a, b in zip(frame_ids(alias), expected)))
        owned_errors.append(sum(a != b for a, b in zip(frame_ids(owned), expected)))

    fig, (ax, errors) = plt.subplots(
        2, 1, figsize=(8.7, 4.6), sharex=True, layout="constrained",
        gridspec_kw={"height_ratios": [1, 2]},
    )
    fig.patch.set_facecolor("#f8fafc")
    ax.set_title("A circular DMA half has a limited read window", loc="left", weight="bold")
    for left, right, color, label in (
        (0, size, "#ddeaf8", "DMA fills A"),
        (size, 2 * size, "#d9efe7", "DMA fills B\nCPU may copy completed A"),
        (2 * size, 3 * size, "#fae7dc", "DMA reuses A"),
    ):
        ax.axvspan(left, right, color=color)
        ax.text((left + right) / 2, 0.48, label, ha="center", va="center", fontsize=10)
    ax.set_yticks([])
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(bottom=False)

    errors.step(ticks, borrowed_errors, where="post", color="#9a421f", linewidth=2.3,
                label="Old A view")
    errors.plot(ticks, owned_errors, "--", color="#206457", linewidth=1.8,
                label="Owned copy")
    errors.axvline(2 * size, color="#64748b", ls=":", linewidth=1.5)
    errors.annotate("A is eligible for reuse\nbefore any mismatch is visible",
                    (2 * size, 0), xytext=(2 * size - 95, 30),
                    arrowprops={"arrowstyle": "->", "color": "#64748b"},
                    color="#293749", fontsize=9)
    errors.set(xlim=(0, 3 * size), ylim=(-4, size + 9),
               xticks=[0, size, 2 * size, 3 * size], yticks=[0, 32, 64, 96, size],
               xlabel="Stereo frame ticks", ylabel="Wrong frame IDs\nin completed block A")
    errors.spines[["top", "right"]].set_visible(False)
    errors.grid(axis="y", color="#e0e7ef")
    errors.legend(loc="upper left", frameon=False)
    fig.savefig(Path(__file__).with_name("i2s-dma-reuse.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
