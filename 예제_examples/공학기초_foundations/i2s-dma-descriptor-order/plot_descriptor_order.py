"""Draw the descriptor and payload event traces from the executable model."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from descriptor_order import SCENARIOS, run


def main() -> None:
    panels = (
        ("OWN early, payload sync", SCENARIOS[1]),
        ("Barrier, no payload sync", SCENARIOS[2]),
        ("Barrier and payload sync", SCENARIOS[3]),
    )
    fig, axes = plt.subplots(2, 3, sharex=True, figsize=(12, 5.4), layout="constrained",
                             gridspec_kw={"height_ratios": [1.25, 1]})
    fig.patch.set_facecolor("#f8fafc")
    fig.suptitle("I²S RX DMA: descriptor publication and payload visibility",
                 x=0.022, ha="left", fontsize=17, weight="bold")
    for col, (title, (_, order, barrier, sync)) in enumerate(panels):
        control, payload = axes[:, col]
        trace = run(order, barrier=barrier, sync_payload=sync)
        ticks = [s.tick for s in trace]
        for axis in (control, payload):
            axis.axvspan(1, 4.05, color="#ebf2f8", zorder=0)
            axis.grid(axis="x", color="#dae4ea", lw=0.7)
            axis.spines[["top", "right"]].set_visible(False)
            axis.set_xlim(-0.12, 7.25)
        control.set_title(title, loc="left", fontsize=12)
        for offset, values, color in [
            (0, [s.descriptor_frames == 128 for s in trace], "#6e4a8d"),
            (1, [s.descriptor_address == "B" for s in trace], "#196694"),
            (2, [s.dma_owns for s in trace], "#176750"),
        ]:
            control.step(ticks, [offset + 0.6 * value for value in values],
                         where="post", color=color, lw=2)
        control.set(yticks=[0.3, 1.3, 2.3], yticklabels=["LEN=128", "ADDR=B", "OWN"],
                    ylim=(-0.3, 3.2))
        accepted = next(s for s in trace if s.latched is not None)
        control.axvline(accepted.tick, color="#a54c2d", lw=1.4, ls=":")
        address, frames = accepted.latched
        control.text(accepted.tick + 0.09, 2.83, f"Latch {address}/{frames}",
                     color="#994226", fontsize=9)
        payload.step(ticks, [s.ram_b_first for s in trace], where="post",
                     color="#00676b", lw=2, label="RAM B")
        payload.scatter(7, trace[-1].cpu_b_read, color="#a0375e", s=42, zorder=4,
                        label="CPU reads B")
        payload.set(yticks=[20, 1000], ylim=(-140, 1500))
        payload.set_xticks(ticks)
        payload.set_xlabel("Model event")
    axes[1, 0].legend(loc="upper left", fontsize=9, framealpha=0.94)
    axes[1, 0].set_ylabel("First frame ID")
    fig.savefig(Path(__file__).with_name("dma-descriptor-order-trace.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
