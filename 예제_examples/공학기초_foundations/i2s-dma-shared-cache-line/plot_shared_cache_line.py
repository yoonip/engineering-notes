"""Plot the event trace of the four DMA cache-line teaching experiments."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from shared_cache_line import MODES, observe


def main() -> None:
    titles = ("Shared line\nInvalidate", "Shared line\nClean and invalidate",
              "Separate lines\nEarly read, no sync", "Separate lines\nChecked handoff")
    modes = (*MODES[:2], MODES[3], MODES[2])
    fig, axes = plt.subplots(2, 4, sharex=True, sharey="row",
                             figsize=(12.4, 5.5), layout="constrained")
    fig.patch.set_facecolor("#f8fafc")
    fig.suptitle("I²S receive: why the whole cache line matters",
                 x=0.022, ha="left", fontsize=17, weight="bold")
    for column, (mode, title) in enumerate(zip(modes, titles)):
        audio, count = axes[:, column]
        trace = observe(mode)
        ticks = [row.tick for row in trace]
        for axis in (audio, count):
            axis.axvspan(1, 4, color="#edf4f8", zorder=0)
            axis.axvline(5, color="#a3522b", ls=":", lw=1.4)
            axis.grid(axis="y", color="#dfe7ed")
            axis.spines[["top", "right"]].set_visible(False)
            axis.set_xlim(-0.2, 6.35)
        audio.set_title(title, fontsize=11, loc="left", pad=8)
        audio.step(ticks, [row.pcm_ram for row in trace], where="post", color="#10646b", lw=2,
                   label="RAM first frame")
        audio.scatter(6, trace[-1].pcm_cpu_read, s=49, color="#912a4d", zorder=4,
                      label="CPU at read")
        audio.set(yticks=[16, 256], ylim=(-32, 300))
        count.step(ticks, [row.counter_ram for row in trace], where="post", color="#10646b", lw=2,
                   label="RAM counter")
        count.step(ticks, [row.counter_cpu_visible for row in trace], where="post",
                   color="#912a4d", lw=1.7, ls="--", label="CPU-visible counter")
        count.set(yticks=[7, 9], ylim=(6.45, 9.55), xticks=ticks, xlabel="Model event")
    axes[0, 0].set_ylabel("First PCM frame ID")
    axes[1, 0].set_ylabel("CPU-owned counter")
    axes[0, 0].legend(loc="upper left", fontsize=8, framealpha=0.93)
    axes[1, 0].legend(loc="upper left", fontsize=8, framealpha=0.93)
    fig.savefig(Path(__file__).with_name("shared-cache-line-trace.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
