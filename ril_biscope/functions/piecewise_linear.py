"""Continuous piecewise-linear FIFO arrival-time functions."""

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
import math
from typing import Any, Iterable, Sequence

EPSILON = 1e-9
Point = tuple[float, float]


def _as_point(point: Sequence[float]) -> Point:
    if len(point) != 2:
        raise ValueError(f"breakpoint must have length 2, got {point!r}")
    return (float(point[0]), float(point[1]))


@dataclass(frozen=True, slots=True)
class PiecewiseLinearFunction:
    """Continuous piecewise-linear function with explicit boundary behavior.

    The function is defined on `[domain_start, domain_end]`. Evaluation outside
    that domain raises `ValueError` unless `extrapolate=True` is passed.
    Breakpoint times must be strictly increasing. Arrival values must be
    non-decreasing and no earlier than their corresponding time.
    """

    breakpoints: tuple[Point, ...]

    def __init__(self, breakpoints: Iterable[Sequence[float]]):
        normalized = tuple(_as_point(point) for point in breakpoints)
        object.__setattr__(self, "breakpoints", normalized)
        self._validate()

    def _validate(self) -> None:
        if len(self.breakpoints) < 2:
            raise ValueError("PiecewiseLinearFunction requires at least two breakpoints")
        previous_time: float | None = None
        previous_value: float | None = None
        for time, value in self.breakpoints:
            if not math.isfinite(time) or not math.isfinite(value):
                raise ValueError("breakpoints must contain finite numbers")
            if previous_time is not None and time <= previous_time:
                raise ValueError("breakpoint times must be strictly increasing")
            if previous_value is not None and value + EPSILON < previous_value:
                raise ValueError("arrival values must be non-decreasing for FIFO")
            if value + EPSILON < time:
                raise ValueError("arrival value must be >= departure time")
            previous_time = time
            previous_value = value

    @property
    def domain_start(self) -> float:
        """Inclusive start of the function domain."""
        return self.breakpoints[0][0]

    @property
    def domain_end(self) -> float:
        """Inclusive end of the function domain."""
        return self.breakpoints[-1][0]

    def get_breakpoints(self) -> tuple[Point, ...]:
        """Return immutable breakpoint pairs."""
        return self.breakpoints

    def _segment_index(self, t: float) -> int:
        times = [point[0] for point in self.breakpoints]
        index = bisect_right(times, t) - 1
        return max(0, min(index, len(self.breakpoints) - 2))

    def evaluate(self, t: float, *, extrapolate: bool = False) -> float:
        """Evaluate the function.

        Values outside the domain are rejected unless `extrapolate=True`, in
        which case the first or last segment slope is extended.
        """
        t = float(t)
        if t < self.domain_start - EPSILON:
            if not extrapolate:
                raise ValueError(f"t={t} is before domain start {self.domain_start}")
            index = 0
        elif t > self.domain_end + EPSILON:
            if not extrapolate:
                raise ValueError(f"t={t} is after domain end {self.domain_end}")
            index = len(self.breakpoints) - 2
        elif abs(t - self.domain_end) <= EPSILON:
            return self.breakpoints[-1][1]
        else:
            index = self._segment_index(t)

        t0, y0 = self.breakpoints[index]
        t1, y1 = self.breakpoints[index + 1]
        if abs(t1 - t0) <= EPSILON:
            raise ValueError("duplicate breakpoint times are not supported")
        alpha = (t - t0) / (t1 - t0)
        return y0 + alpha * (y1 - y0)

    def slope_on_segment(self, index: int) -> float:
        """Return the slope on a segment by zero-based segment index."""
        if index < 0 or index >= len(self.breakpoints) - 1:
            raise IndexError("segment index out of range")
        t0, y0 = self.breakpoints[index]
        t1, y1 = self.breakpoints[index + 1]
        return (y1 - y0) / (t1 - t0)

    def restrict_interval(self, start: float, end: float) -> "PiecewiseLinearFunction":
        """Return a function clipped to `[start, end]`.

        The interval must have positive width and overlap the current domain.
        New boundary values are obtained by linear interpolation.
        """
        start = float(start)
        end = float(end)
        if start > end:
            raise ValueError("restriction start must be <= end")
        if end - start <= EPSILON:
            raise ValueError("restriction interval must have positive width")
        if start < self.domain_start - EPSILON or end > self.domain_end + EPSILON:
            raise ValueError("restriction interval must lie inside the function domain")

        new_points: list[Point] = [(start, self.evaluate(start))]
        for time, value in self.breakpoints:
            if start + EPSILON < time < end - EPSILON:
                new_points.append((time, value))
        new_points.append((end, self.evaluate(end)))
        return PiecewiseLinearFunction(new_points)

    def compose(self, other: "PiecewiseLinearFunction") -> "PiecewiseLinearFunction":
        """Return `self(other(t))` as an exact piecewise-linear composition.

        The composition adds preimages of this function's breakpoints through
        each segment of `other`; this is exact for monotone piecewise-linear
        functions. Values outside `self`'s domain are evaluated by extrapolating
        boundary slopes to keep long path extensions well-defined.
        """
        candidate_times: set[float] = {point[0] for point in other.breakpoints}
        self_break_times = [point[0] for point in self.breakpoints]

        for left, right in zip(other.breakpoints, other.breakpoints[1:]):
            t0, y0 = left
            t1, y1 = right
            if abs(y1 - y0) <= EPSILON:
                continue
            lower = min(y0, y1)
            upper = max(y0, y1)
            for breakpoint_time in self_break_times:
                if lower + EPSILON < breakpoint_time < upper - EPSILON:
                    alpha = (breakpoint_time - y0) / (y1 - y0)
                    if -EPSILON <= alpha <= 1 + EPSILON:
                        candidate_times.add(t0 + alpha * (t1 - t0))

        points = sorted(candidate_times)
        composed = [(time, self.evaluate(other.evaluate(time), extrapolate=True)) for time in points]
        return PiecewiseLinearFunction(_dedupe_points(composed))

    def is_non_decreasing(self) -> bool:
        """Return True when breakpoint values are non-decreasing."""
        return all(
            right[1] + EPSILON >= left[1]
            for left, right in zip(self.breakpoints, self.breakpoints[1:])
        )

    def validate_fifo(self) -> bool:
        """Validate FIFO arrival semantics."""
        self._validate()
        return True

    def min_minus_identity(self, *, samples_per_segment: int = 0) -> float:
        """Return `min_t f(t) - t`.

        For a piecewise-linear function this minimum occurs at segment
        endpoints. Optional samples are accepted for auditability.
        """
        values = [value - time for time, value in self.breakpoints]
        if samples_per_segment > 0:
            for left, right in zip(self.breakpoints, self.breakpoints[1:]):
                t0, _ = left
                t1, _ = right
                for index in range(1, samples_per_segment + 1):
                    t = t0 + (t1 - t0) * index / (samples_per_segment + 1)
                    values.append(self.evaluate(t) - t)
        return min(values)

    def max_minus_identity(self) -> float:
        """Return `max_t f(t) - t` over breakpoint endpoints."""
        return max(value - time for time, value in self.breakpoints)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-compatible dictionary."""
        return {"type": "piecewise_linear", "breakpoints": [list(point) for point in self.breakpoints]}

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "PiecewiseLinearFunction":
        """Deserialize from a dictionary."""
        return cls(payload["breakpoints"])


def _dedupe_points(points: Iterable[Point]) -> list[Point]:
    sorted_points = sorted(points)
    deduped: list[Point] = []
    for time, value in sorted_points:
        if deduped and abs(time - deduped[-1][0]) <= EPSILON:
            deduped[-1] = (deduped[-1][0], value)
        else:
            deduped.append((time, value))
    return deduped
