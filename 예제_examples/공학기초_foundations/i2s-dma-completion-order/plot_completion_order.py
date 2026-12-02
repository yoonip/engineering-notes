"""Draw the four controlled DMA completion cases."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from completion_order import CASES, run


def main() -> None:
    titles = ("Length read too early", "RX synchronization skipped",
              "Ordered CPU read and sync", "Device sets DONE too early")
    fig, axes = plt.subplots(2, 4, figsize=(13.5, 5.4), sharex=True,
                             layout="constrained")
    fig.patch.set_facecolor("#f8fafc")
    fig.suptitle("I²S RX DMA: DONE, descriptor length and received samples",
                 x=0.022, ha="left", fontsize=17, weight="bold")
    for column, ((_, barrier, sync, fault), title) in enumerate(zip(CASES, titles)):
        signals, pcm = axes[:, column]
        trace, result = run(read_barrier=barrier, sync=sync, early_done=fault)
        ticks = [event.tick for event in trace]
        consume = next(event.tick for event in trace if event.cpu_length_bytes is not None)
        for axis in (signals, pcm):
            axis.axvline(consume, color="#a54627", ls=":", linewidth=1.4)
            axis.grid(axis="x", color="#dfe7ed")
            axis.spines[["right", "top"]].set_visible(False)
            axis.set_xlim(-0.13, 5.32)
        signals.set_title(title, loc="left", fontsize=11)
        signals.step(ticks, [1.0 + 0.65 * event.done for event in trace],
                     where="post", color="#186a55", lw=2)
        signals.step(ticks, [0.65 * (event.length_visible == 896) for event in trace],
                     where="post", color="#20638d", lw=2)
        signals.set(yticks=[0.325, 1.325], yticklabels=["LEN=896", "DONE"],
                    ylim=(-0.25, 2.04))
        if not barrier:
            signals.scatter(1, 0, marker="v", color="#a0385d", s=35, zorder=4)
            signals.text(0.3, 0.2, "CPU retains 512", color="#8c3150", fontsize=8.5)
        pcm.step(ticks, [event.ram_first for event in trace], where="post",
                 color="#00666c", lw=2, label="RAM first ID")
        pcm.scatter(consume, result.frames[0], s=41, color="#a0385d", zorder=4,
                    label="CPU snapshot")
        pcm.text(2.58, 0.79, f"CPU: {len(result.frames)} frames", fontsize=9,
                 color="#5a2650", transform=pcm.get_xaxis_transform())
        pcm.set(yticks=[20, 1000], ylim=(-145, 1350), xticks=ticks, xlabel="Model event")
    axes[1, 0].set_ylabel("First frame ID")
    axes[1, 0].legend(loc="upper left", fontsize=8, framealpha=0.94)
    fig.savefig(Path(__file__).with_name("dma-rx-completion-order.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
