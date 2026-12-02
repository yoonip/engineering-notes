"""Evaluate a binary ranking by distinct score cutoffs using exact fractions."""

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import groupby


type Row = tuple[str, int, bool]

EXAMPLE: tuple[Row, ...] = (
    ("A", 90, True),
    ("B", 80, True),
    ("C", 80, False),
    ("D", 80, False),
    ("E", 60, True),
    ("F", 40, False),
    ("G", 20, False),
    ("H", 10, False),
)


@dataclass(frozen=True)
class Point:
    threshold: int
    selected: int
    true_positives: int
    positives: int

    @property
    def precision(self) -> Fraction:
        return Fraction(self.true_positives, self.selected)

    @property
    def recall(self) -> Fraction | None:
        if self.positives == 0:
            return None
        return Fraction(self.true_positives, self.positives)


def score(row: Row) -> int:
    return row[1]


def threshold_points(rows: Sequence[Row]) -> list[Point]:
    if not rows:
        raise ValueError("at least one labelled observation is required")
    positives = sum(row[2] for row in rows)
    ordered = sorted(rows, key=score, reverse=True)
    selected = true_positives = 0
    points = []
    for cutoff, group in groupby(ordered, key=score):
        for _, _, is_positive in group:
            selected += 1
            true_positives += is_positive
        points.append(Point(cutoff, selected, true_positives, positives))
    return points


def areas(points: Sequence[Point]) -> tuple[Fraction, Fraction] | None:
    """Return non-interpolated AP and linear trapezoid area for descending cutoffs."""
    if not points or points[-1].positives == 0:
        return None
    previous_precision = Fraction(1)
    previous_true_positives = 0
    ap = trapezoid = Fraction(0)
    for point in points:
        recall_gain = Fraction(
            point.true_positives - previous_true_positives, point.positives
        )
        ap += recall_gain * point.precision
        trapezoid += recall_gain * (previous_precision + point.precision) / 2
        previous_precision = point.precision
        previous_true_positives = point.true_positives
    return ap, trapezoid


def top_k_true_positive_bounds(rows: Sequence[Row], k: int) -> tuple[int, int]:
    """Compute the smallest and largest TP counts possible at a tied cutoff."""
    if not 1 <= k <= len(rows):
        raise ValueError("k must be between 1 and the number of observations")
    ordered = sorted(rows, key=score, reverse=True)
    cutoff = score(ordered[k - 1])
    above = [row for row in ordered if score(row) > cutoff]
    tied = [row for row in ordered if score(row) == cutoff]
    confirmed = sum(row[2] for row in above)
    tied_positives = sum(row[2] for row in tied)
    tied_negatives = len(tied) - tied_positives
    slots = k - len(above)
    minimum = confirmed + max(0, slots - tied_negatives)
    maximum = confirmed + min(slots, tied_positives)
    return minimum, maximum


def main() -> None:
    points = threshold_points(EXAMPLE)
    print("threshold  selected  TP  FP  precision  recall")
    for point in points:
        false_positives = point.selected - point.true_positives
        print(
            f"{point.threshold:>9}  {point.selected:>8}  {point.true_positives:>2}  "
            f"{false_positives:>2}  {str(point.precision):>9}  {point.recall}"
        )
    ap, trapezoid = areas(points)
    low, high = top_k_true_positive_bounds(EXAMPLE, 2)
    print(f"AP={ap}; trapezoid area={trapezoid}")
    print(f"top-2 precision={Fraction(low, 2)}..{Fraction(high, 2)}")
    print(f"top-2 recall={Fraction(low, 3)}..{Fraction(high, 3)}")


if __name__ == "__main__":
    main()
