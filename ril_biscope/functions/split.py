"""Deterministic split-function pruning."""

from __future__ import annotations

from dataclasses import dataclass

from ril_biscope.functions.path_function_pair import PathFunctionPair
from ril_biscope.functions.piecewise_linear import EPSILON


@dataclass(slots=True)
class SplitFunctionOptimizer:
    """Remove departure subintervals that cannot satisfy the total budget."""

    enabled: bool = True

    def split(
        self,
        path_pair: PathFunctionPair,
        current_node_id: object,
        budget: float,
        remaining_lower_bound: float,
        domain: tuple[float, float] | None = None,
    ) -> list[PathFunctionPair]:
        """Return feasible restrictions of `path_pair`.

        A departure time `t` remains feasible only if

        `arrival_function(t) <= t + budget - remaining_lower_bound`.
        """
        if not self.enabled:
            return [path_pair]

        start = path_pair.domain_start if domain is None else max(path_pair.domain_start, float(domain[0]))
        end = path_pair.domain_end if domain is None else min(path_pair.domain_end, float(domain[1]))
        if end - start <= EPSILON:
            return []

        function = path_pair.arrival_function.restrict_interval(start, end)
        bound = float(budget) - float(remaining_lower_bound)

        points = {start, end}
        for time, _ in function.get_breakpoints():
            if start + EPSILON < time < end - EPSILON:
                points.add(time)
        sorted_points = sorted(points)

        feasible_intervals: list[tuple[float, float]] = []
        for left, right in zip(sorted_points, sorted_points[1:]):
            if right - left <= EPSILON:
                continue
            g_left = function.evaluate(left) - left - bound
            g_right = function.evaluate(right) - right - bound
            if g_left <= EPSILON and g_right <= EPSILON:
                feasible_intervals.append((left, right))
                continue
            if g_left > EPSILON and g_right > EPSILON:
                continue
            denominator = g_right - g_left
            if abs(denominator) <= EPSILON:
                continue
            root = left + (0.0 - g_left) * (right - left) / denominator
            root = min(max(root, left), right)
            if g_left <= EPSILON < g_right and root - left > EPSILON:
                feasible_intervals.append((left, root))
            elif g_left > EPSILON >= g_right and right - root > EPSILON:
                feasible_intervals.append((root, right))

        merged = _merge_intervals(feasible_intervals)
        result: list[PathFunctionPair] = []
        for left, right in merged:
            if right - left > EPSILON:
                result.append(path_pair.restrict_interval(left, right))
        return result


def _merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not intervals:
        return []
    intervals = sorted(intervals)
    merged = [intervals[0]]
    for start, end in intervals[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end + EPSILON:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged
