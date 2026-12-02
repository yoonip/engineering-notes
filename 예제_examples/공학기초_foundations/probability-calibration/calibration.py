"""Exact binary probability metrics for a synthetic, discrete-score example."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path


@dataclass(frozen=True)
class ScoreGroup:
    probability: F
    count: int
    positive: int

    @property
    def observed(self):
        return F(self.positive, self.count)


@dataclass(frozen=True)
class Metrics:
    brier: F
    reliability: F
    resolution: F
    uncertainty: F
    accuracy: F
    auc: F | None


def combine(groups):
    totals = defaultdict(lambda: [0, 0])
    for group in groups:
        if (not 0 <= group.probability <= 1 or group.count <= 0
                or not 0 <= group.positive <= group.count):
            raise ValueError("invalid probability or group counts")
        counts = totals[group.probability]
        counts[0] += group.count
        counts[1] += group.positive
    if not totals:
        raise ValueError("at least one score group is required")
    return [ScoreGroup(p, count, positive)
            for p, (count, positive) in sorted(totals.items())]


def evaluate(groups, threshold=F(1, 2)):
    groups = combine(groups)
    total = sum(g.count for g in groups)
    positive = sum(g.positive for g in groups)
    prevalence = F(positive, total)
    brier = reliability = resolution = F(0)
    correct = previous_negatives = 0
    concordant = F(0)

    for g in groups:
        negative = g.count - g.positive
        p, observed = g.probability, g.observed
        weight = F(g.count, total)
        brier += (g.positive * (1 - p)**2 + negative * p**2) / total
        reliability += weight * (p - observed)**2
        resolution += weight * (observed - prevalence)**2
        correct += g.positive if p >= threshold else negative
        # The groups are sorted by score. Score ties contribute one half.
        concordant += g.positive * previous_negatives + F(g.positive * negative, 2)
        previous_negatives += negative

    auc = concordant / (positive * previous_negatives) if positive and previous_negatives else None
    uncertainty = prevalence * (1 - prevalence)
    return Metrics(brier, reliability, resolution, uncertainty, F(correct, total), auc)


def fit_lookup(groups):
    return {g.probability: g.observed for g in combine(groups)}


def apply_lookup(groups, lookup):
    return [ScoreGroup(lookup[g.probability], g.count, g.positive) for g in groups]


def fixture(each, positives):
    return [ScoreGroup(p, each, count) for p, count in
            zip((F(1, 10), F(2, 5), F(9, 10)), positives)]


def expected(label, actual, reference):
    if actual != reference:
        raise RuntimeError(f"{label}: expected {reference}, got {actual}")


def run_examples():
    calibration = fixture(30, (6, 9, 21))
    held_out = fixture(40, (8, 12, 28))
    shifted = fixture(40, (4, 6, 14))
    lookup = fit_lookup(calibration)
    corrected = apply_lookup(held_out, lookup)
    after_shift = apply_lookup(shifted, lookup)
    constant = [ScoreGroup(F(2, 5), 120, 48)]

    base = evaluate(held_out)
    fixed = evaluate(corrected)
    baseline = evaluate(constant)
    changed = evaluate(after_shift)
    expected("raw Brier", base.brier, F(16, 75))
    expected("calibrated Brier", fixed.brier, F(29, 150))
    expected("constant Brier", baseline.brier, F(6, 25))
    expected("same AUC", (base.auc, fixed.auc), (F(79, 108), F(79, 108)))
    expected("same decision accuracy", (base.accuracy, fixed.accuracy), (F(11, 15), F(11, 15)))
    expected("constant score gives tied ranking", baseline.auc, F(1, 2))
    expected("calibration disappeared after shift", changed.reliability, F(31, 600))
    split_equal_score = [ScoreGroup(F(2, 5), 40, n) for n in (8, 12, 28)]
    expected("equal scores must be combined", evaluate(split_equal_score), baseline)
    expected("AUC undefined for one class", evaluate([ScoreGroup(F(1), 3, 3)]).auc, None)

    print("Case                Brier      REL        RES        UNC        Accuracy   ROC AUC")
    for title, m in (("Raw", base), ("Lookup calibrated", fixed), ("Constant", baseline),
                     ("Old lookup, shift", changed)):
        expected("decomposition", m.brier, m.reliability - m.resolution + m.uncertainty)
        numbers = (m.brier, m.reliability, m.resolution, m.uncertainty, m.accuracy, m.auc)
        print(f"{title:19} " + "   ".join(f"{float(x):.6f}" for x in numbers))
    print("PASS: grouped scores, ranking, threshold, Brier decomposition, and shift checks")
    return held_out, corrected, constant, after_shift


def write_plot(raw, corrected, constant, shifted, destination):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})
    fig, (first, second) = plt.subplots(1, 2, figsize=(8.9, 4.35))
    fig.subplots_adjust(left=0.095, right=0.97, top=0.73, bottom=0.18, wspace=0.32)
    fig.text(0.093, 0.937, "Do predicted probabilities match observed rates?",
             fontweight="bold", fontsize=15, color="#1b354a")
    fig.text(0.094, 0.875, "Synthetic binary outcomes · 40 per original score · constant combines all 120",
             color="#4d6576")
    for ax in (first, second):
        ax.plot([0, 1], [0, 1], color="#7c8997", lw=1, ls="--", label="Ideal agreement")
        ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="Predicted probability", ylabel="Observed positive rate")
        ax.grid(color="#e2e9ef")
        ax.set_axisbelow(True)
        ax.spines[["right", "top"]].set_visible(False)

    def points(ax, data, color, marker, title):
        ax.scatter([g.probability for g in data], [g.observed for g in data],
                   color=color, marker=marker, s=43, zorder=3, label=title)

    points(first, raw, "#a1482a", "o", "Raw scores")
    points(first, corrected, "#175d96", "s", "Lookup applied")
    points(first, constant, "#684a78", "D", "Constant baseline")
    points(second, corrected, "#175d96", "s", "Original evaluation")
    points(second, shifted, "#a1482a", "o", "Shifted population")
    first.set_title("A  Separate evaluation data", loc="left", fontweight="bold")
    second.set_title("B  Same lookup after a shift", loc="left", fontweight="bold")
    for ax in (first, second):
        ax.legend(frameon=False, fontsize=7.4, loc="upper left")
    fig.savefig(destination, dpi=155, facecolor="white")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plot", type=Path, help="produce the figure (requires Matplotlib)")
    args = parser.parse_args()
    points = run_examples()
    if args.plot is not None:
        write_plot(*points, args.plot)


if __name__ == "__main__":
    main()
