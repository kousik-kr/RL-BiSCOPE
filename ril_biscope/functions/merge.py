"""Merge-breakpoint compression with explicit error tracking."""

from __future__ import annotations

from dataclasses import dataclass
import random
from statistics import mean

from ril_biscope.functions.path_function_pair import PathFunctionPair
from ril_biscope.functions.piecewise_linear import EPSILON, PiecewiseLinearFunction


@dataclass(frozen=True, slots=True)
class MergeResult:
    """Result of merge-breakpoint compression."""

    path_pair: PathFunctionPair
    removed_breakpoints: int
    max_delta: float
    delta_distribution: tuple[float, ...]

    @property
    def mean_delta(self) -> float:
        """Mean delta across removed breakpoints."""
        return mean(self.delta_distribution) if self.delta_distribution else 0.0


@dataclass(slots=True)
class MergeBreakpointOptimizer:
    """Approximate clustered-breakpoint compression.

    The optimizer can be disabled for exact experiments. When enabled, removed
    arrival breakpoints are audited against linear interpolation between kept
    neighbors. Score functions remain unchanged except for deterministic
    adjacent-interval merging already performed by the score function class.
    """

    merge_radius: float = 0.0
    max_allowed_delta: float | None = None
    seed: int | None = None
    deterministic_score_mode: bool = True
    enabled: bool = False

    def compress(self, path_pair: PathFunctionPair) -> MergeResult:
        """Compress a path pair and return error statistics."""
        if not self.enabled or self.merge_radius <= 0:
            return MergeResult(path_pair, 0, 0.0, tuple())

        rng = random.Random(self.seed)
        points = list(path_pair.arrival_function.get_breakpoints())
        if len(points) <= 2:
            return MergeResult(path_pair, 0, 0.0, tuple())

        kept = [points[0]]
        removed_deltas: list[float] = []
        index = 1
        while index < len(points) - 1:
            previous = kept[-1]
            current = points[index]
            following = points[index + 1]
            if current[0] - previous[0] <= self.merge_radius:
                estimated = _linear_interpolate(previous, following, current[0])
                delta = abs(estimated - current[1])
                if self.max_allowed_delta is None or delta <= self.max_allowed_delta + EPSILON:
                    removed_deltas.append(delta)
                    index += 1
                    continue
            # Seeded tie-break hook keeps deterministic behavior if future score
            # compression needs weighted choices.
            if not self.deterministic_score_mode:
                rng.random()
            kept.append(current)
            index += 1
        kept.append(points[-1])

        if len(kept) == len(points):
            return MergeResult(path_pair, 0, 0.0, tuple())

        compressed_arrival = PiecewiseLinearFunction(kept)
        compressed_pair = PathFunctionPair(
            compressed_arrival,
            path_pair.score_function,
            path_pair.domain_start,
            path_pair.domain_end,
            metadata={**(path_pair.metadata or {}), "merge_max_delta": max(removed_deltas) if removed_deltas else 0.0},
        )
        return MergeResult(
            compressed_pair,
            len(points) - len(kept),
            max(removed_deltas) if removed_deltas else 0.0,
            tuple(removed_deltas),
        )


def _linear_interpolate(left: tuple[float, float], right: tuple[float, float], x_value: float) -> float:
    x0, y0 = left
    x1, y1 = right
    if abs(x1 - x0) <= EPSILON:
        return y0
    alpha = (x_value - x0) / (x1 - x0)
    return y0 + alpha * (y1 - y0)
