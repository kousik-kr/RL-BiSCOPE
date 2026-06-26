"""Path retrieval / GetResult for BiSCOPE."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ril_biscope.core.label import Label
from ril_biscope.functions.piecewise_linear import EPSILON
from ril_biscope.query.interval_cpo_query import IntervalCPOQuery
from ril_biscope.search.frontier import SharedFrontierState
from ril_biscope.search.metrics import SearchMetrics


@dataclass(slots=True)
class BiSCOPEResult:
    """Result returned by deterministic and RL-guided runners."""

    path: list[Any] = field(default_factory=list)
    departure_time: float | None = None
    score: float = 0.0
    arrival_time: float | None = None
    feasible: bool = False
    runtime: float = 0.0
    metrics: dict[str, Any] = field(default_factory=dict)
    used_fallback: bool = False
    fallback_reason: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Serialize result."""
        return {
            "path": self.path,
            "departure_time": self.departure_time,
            "score": self.score,
            "arrival_time": self.arrival_time,
            "feasible": self.feasible,
            "runtime": self.runtime,
            "metrics": self.metrics,
            "used_fallback": self.used_fallback,
            "fallback_reason": self.fallback_reason,
            "metadata": self.metadata,
        }


@dataclass(slots=True)
class PathRetrievalEngine:
    """Combine forward and backward labels at intersection nodes."""

    sample_midpoints: bool = True

    def retrieve(
        self,
        frontier_state: SharedFrontierState,
        query: IntervalCPOQuery,
        metrics: SearchMetrics | None = None,
    ) -> BiSCOPEResult:
        """Return the globally best feasible label-pair result."""
        best: BiSCOPEResult | None = None
        pairs_checked = 0

        for node_id in sorted(frontier_state.get_intersection_nodes(), key=str):
            forward_labels = frontier_state.get_forward_labels(node_id)
            backward_labels = frontier_state.get_backward_labels(node_id)
            for forward_label in forward_labels:
                for backward_label in backward_labels:
                    pairs_checked += 1
                    candidate = self._combine_pair(forward_label, backward_label, query)
                    if candidate is None:
                        continue
                    if best is None or _is_better(candidate, best):
                        best = candidate

        if metrics is not None:
            metrics.path_retrieval_pairs_checked += pairs_checked

        if best is None:
            return BiSCOPEResult(feasible=False, metadata={"pairs_checked": pairs_checked})
        best.metadata["pairs_checked"] = pairs_checked
        return best

    def _combine_pair(
        self,
        forward_label: Label,
        backward_label: Label,
        query: IntervalCPOQuery,
    ) -> BiSCOPEResult | None:
        sample_times = _candidate_departure_times(forward_label, backward_label, query, self.sample_midpoints)
        best: BiSCOPEResult | None = None

        for departure in sample_times:
            try:
                meet_time = forward_label.path_function_pair.evaluate_arrival(departure)
                arrival = backward_label.path_function_pair.evaluate_arrival(meet_time)
                if arrival > departure + float(query.budget) + EPSILON:
                    continue
                score = (
                    forward_label.path_function_pair.evaluate_score(departure)
                    + backward_label.path_function_pair.evaluate_score(meet_time)
                )
            except Exception:
                continue

            path = _join_traces(forward_label, backward_label)
            if len(path) != len(set(path)):
                continue

            candidate = BiSCOPEResult(
                path=list(path),
                departure_time=departure,
                score=score,
                arrival_time=arrival,
                feasible=True,
            )
            if best is None or _is_better(candidate, best):
                best = candidate
        return best


def _candidate_departure_times(
    forward_label: Label,
    backward_label: Label,
    query: IntervalCPOQuery,
    sample_midpoints: bool,
) -> list[float]:
    points = {float(query.t_dep_start), float(query.t_dep_end)}
    start = max(query.t_dep_start, forward_label.path_function_pair.domain_start)
    end = min(query.t_dep_end, forward_label.path_function_pair.domain_end)
    points.update([start, end])
    for time, _ in forward_label.path_function_pair.arrival_function.get_breakpoints():
        if start - EPSILON <= time <= end + EPSILON:
            points.add(time)

    # Add preimages of backward boundaries through the forward arrival function.
    backward_boundaries = set(backward_label.path_function_pair.score_function.get_breakpoints())
    backward_boundaries.update(time for time, _ in backward_label.path_function_pair.arrival_function.get_breakpoints())
    forward_points = forward_label.path_function_pair.arrival_function.get_breakpoints()
    for left, right in zip(forward_points, forward_points[1:]):
        t0, y0 = left
        t1, y1 = right
        if t1 < start - EPSILON or t0 > end + EPSILON:
            continue
        if abs(y1 - y0) <= EPSILON:
            continue
        for boundary in backward_boundaries:
            lower = min(y0, y1)
            upper = max(y0, y1)
            if lower + EPSILON < boundary < upper - EPSILON:
                alpha = (boundary - y0) / (y1 - y0)
                points.add(t0 + alpha * (t1 - t0))

    points = {min(max(point, start), end) for point in points if start - EPSILON <= point <= end + EPSILON}
    sorted_points = sorted(points)
    if sample_midpoints:
        for left, right in zip(sorted_points, sorted_points[1:]):
            if right - left > EPSILON:
                points.add((left + right) / 2.0)
    return sorted(points)


def _join_traces(forward_label: Label, backward_label: Label) -> tuple[Any, ...]:
    forward_trace = forward_label.reconstruct_node_sequence()
    backward_trace = backward_label.reconstruct_node_sequence()
    if not forward_trace or not backward_trace:
        return tuple()
    if forward_trace[-1] != backward_trace[0]:
        return tuple(forward_trace + backward_trace)
    return tuple(forward_trace + backward_trace[1:])


def _is_better(candidate: BiSCOPEResult, incumbent: BiSCOPEResult) -> bool:
    if candidate.score > incumbent.score + EPSILON:
        return True
    if abs(candidate.score - incumbent.score) <= EPSILON:
        if incumbent.arrival_time is None:
            return True
        return (candidate.arrival_time or float("inf")) < incumbent.arrival_time
    return False
