"""Piecewise-constant score functions."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Iterable, Sequence

from ril_biscope.functions.piecewise_linear import EPSILON, PiecewiseLinearFunction

Interval = tuple[float, float, float]


def _as_interval(interval: Sequence[float]) -> Interval:
    if len(interval) != 3:
        raise ValueError(f"interval must have length 3, got {interval!r}")
    return (float(interval[0]), float(interval[1]), float(interval[2]))


@dataclass(frozen=True, slots=True)
class PiecewiseConstantFunction:
    """Piecewise-constant function using left-closed, right-open intervals.

    Intervals are `[start, end)` except that evaluating exactly at the global
    domain end returns the last interval value when an interval ends there.
    Gaps are allowed and evaluate to `default_value`.
    """

    intervals: tuple[Interval, ...]
    default_value: float = 0.0
    domain_start: float = 0.0
    domain_end: float = 1440.0

    def __init__(
        self,
        intervals: Iterable[Sequence[float]] = (),
        *,
        default_value: float = 0.0,
        domain: tuple[float, float] | None = None,
    ):
        normalized = tuple(_as_interval(interval) for interval in intervals)
        if domain is None:
            if normalized:
                domain = (
                    min(interval[0] for interval in normalized),
                    max(interval[1] for interval in normalized),
                )
            else:
                domain = (0.0, 1440.0)
        object.__setattr__(self, "intervals", normalized)
        object.__setattr__(self, "default_value", float(default_value))
        object.__setattr__(self, "domain_start", float(domain[0]))
        object.__setattr__(self, "domain_end", float(domain[1]))
        self._validate()

    def _validate(self) -> None:
        if self.domain_start > self.domain_end:
            raise ValueError("domain_start must be <= domain_end")
        previous_end: float | None = None
        for start, end, value in self.intervals:
            if not all(math.isfinite(x) for x in (start, end, value)):
                raise ValueError("intervals must contain finite numbers")
            if end <= start:
                raise ValueError("piecewise-constant intervals must have positive width")
            if start < self.domain_start - EPSILON or end > self.domain_end + EPSILON:
                raise ValueError("intervals must lie inside the declared domain")
            if previous_end is not None and start < previous_end - EPSILON:
                raise ValueError("piecewise-constant intervals must be sorted and non-overlapping")
            previous_end = end

    @classmethod
    def constant(cls, value: float, start: float, end: float) -> "PiecewiseConstantFunction":
        """Create a constant function on `[start, end]`."""
        return cls([(start, end, value)], default_value=value, domain=(start, end))

    def evaluate(self, t: float, *, extrapolate: bool = False) -> float:
        """Evaluate the function under documented boundary semantics."""
        t = float(t)
        if t < self.domain_start - EPSILON or t > self.domain_end + EPSILON:
            if extrapolate:
                return self.default_value
            raise ValueError(f"t={t} is outside domain [{self.domain_start}, {self.domain_end}]")
        if abs(t - self.domain_end) <= EPSILON:
            for start, end, value in reversed(self.intervals):
                if abs(end - self.domain_end) <= EPSILON and start - EPSILON <= t <= end + EPSILON:
                    return value
            return self.default_value
        for start, end, value in self.intervals:
            if start - EPSILON <= t < end - EPSILON:
                return value
        return self.default_value

    def get_breakpoints(self) -> tuple[float, ...]:
        """Return sorted domain and interval boundary breakpoints."""
        points = {self.domain_start, self.domain_end}
        for start, end, _ in self.intervals:
            points.add(start)
            points.add(end)
        return tuple(sorted(points))

    def restrict_interval(self, start: float, end: float) -> "PiecewiseConstantFunction":
        """Return the restriction to `[start, end]`."""
        start = float(start)
        end = float(end)
        if start > end:
            raise ValueError("restriction start must be <= end")
        if end - start <= EPSILON:
            raise ValueError("restriction interval must have positive width")
        if start < self.domain_start - EPSILON or end > self.domain_end + EPSILON:
            raise ValueError("restriction interval must lie inside the function domain")

        intervals: list[Interval] = []
        for left, right, value in self.intervals:
            clipped_start = max(start, left)
            clipped_end = min(end, right)
            if clipped_end - clipped_start > EPSILON:
                intervals.append((clipped_start, clipped_end, value))
        return PiecewiseConstantFunction(
            _merge_adjacent(intervals),
            default_value=self.default_value,
            domain=(start, end),
        )

    def add(self, other: "PiecewiseConstantFunction") -> "PiecewiseConstantFunction":
        """Return the pointwise sum over the common domain."""
        start = max(self.domain_start, other.domain_start)
        end = min(self.domain_end, other.domain_end)
        if end - start <= EPSILON:
            raise ValueError("cannot add functions with empty domain intersection")

        points = {start, end}
        for point in self.get_breakpoints() + other.get_breakpoints():
            if start + EPSILON < point < end - EPSILON:
                points.add(point)
        sorted_points = sorted(points)

        intervals: list[Interval] = []
        for left, right in zip(sorted_points, sorted_points[1:]):
            if right - left <= EPSILON:
                continue
            midpoint = (left + right) / 2.0
            value = self.evaluate(midpoint, extrapolate=True) + other.evaluate(midpoint, extrapolate=True)
            intervals.append((left, right, value))
        default = self.default_value + other.default_value
        return PiecewiseConstantFunction(_merge_adjacent(intervals), default_value=default, domain=(start, end))

    def shifted_lookup(self, arrival_function: PiecewiseLinearFunction) -> "PiecewiseConstantFunction":
        """Return `self(arrival_function(t))`.

        Preimages of all score boundaries are added through each monotone
        arrival segment, so interval boundaries are deterministic.
        """
        candidate_times: set[float] = {point[0] for point in arrival_function.get_breakpoints()}
        score_boundaries = set(self.get_breakpoints())

        for left, right in zip(arrival_function.get_breakpoints(), arrival_function.get_breakpoints()[1:]):
            t0, y0 = left
            t1, y1 = right
            if abs(y1 - y0) <= EPSILON:
                continue
            lower = min(y0, y1)
            upper = max(y0, y1)
            for boundary in score_boundaries:
                if lower + EPSILON < boundary < upper - EPSILON:
                    alpha = (boundary - y0) / (y1 - y0)
                    if -EPSILON <= alpha <= 1 + EPSILON:
                        candidate_times.add(t0 + alpha * (t1 - t0))

        points = sorted(candidate_times)
        intervals: list[Interval] = []
        for left, right in zip(points, points[1:]):
            if right - left <= EPSILON:
                continue
            midpoint = (left + right) / 2.0
            value = self.evaluate(arrival_function.evaluate(midpoint), extrapolate=True)
            intervals.append((left, right, value))
        return PiecewiseConstantFunction(
            _merge_adjacent(intervals),
            default_value=self.default_value,
            domain=(arrival_function.domain_start, arrival_function.domain_end),
        )

    def mean_value(self) -> float:
        """Return the duration-weighted mean over the domain."""
        width = self.domain_end - self.domain_start
        if width <= EPSILON:
            return self.default_value
        points = self.get_breakpoints()
        total = 0.0
        for left, right in zip(points, points[1:]):
            if right - left > EPSILON:
                total += (right - left) * self.evaluate((left + right) / 2.0, extrapolate=True)
        return total / width

    def max_value(self) -> float:
        """Return the maximum interval value over the domain."""
        values = [self.default_value]
        values.extend(interval[2] for interval in self.intervals)
        return max(values)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-compatible dictionary."""
        return {
            "type": "piecewise_constant",
            "intervals": [list(interval) for interval in self.intervals],
            "default_value": self.default_value,
            "domain": [self.domain_start, self.domain_end],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "PiecewiseConstantFunction":
        """Deserialize from a dictionary."""
        return cls(
            payload.get("intervals", []),
            default_value=payload.get("default_value", 0.0),
            domain=tuple(payload.get("domain", (0.0, 1440.0))),
        )


def _merge_adjacent(intervals: Iterable[Interval]) -> list[Interval]:
    sorted_intervals = sorted(intervals)
    merged: list[Interval] = []
    for start, end, value in sorted_intervals:
        if merged and abs(merged[-1][1] - start) <= EPSILON and abs(merged[-1][2] - value) <= EPSILON:
            previous_start, _, previous_value = merged[-1]
            merged[-1] = (previous_start, end, previous_value)
        else:
            merged.append((start, end, value))
    return merged
