"""Fixed-size numeric RL state representation."""

from __future__ import annotations

import math
from typing import Any, Iterable

from ril_biscope.core.direction import Direction
from ril_biscope.graph.model import TDGraph
from ril_biscope.query.interval_cpo_query import IntervalCPOQuery
from ril_biscope.rl.action_space import CandidateAction
from ril_biscope.search.frontier import SharedFrontierState


class RLStateEncoder:
    """Encode candidate labels and global context into finite numeric vectors."""

    feature_dim = 25

    def encode_batch(
        self,
        candidates: Iterable[CandidateAction],
        graph: TDGraph,
        query: IntervalCPOQuery,
        frontier_state: SharedFrontierState | None = None,
        *,
        h_f: dict[Any, float] | None = None,
        h_b: dict[Any, float] | None = None,
        elapsed_time_ratio: float = 0.0,
        current_best_score: float = 0.0,
    ) -> list[list[float]]:
        """Encode a list of candidate state vectors."""
        return [
            self.encode_candidate(
                candidate,
                graph,
                query,
                frontier_state,
                h_f=h_f,
                h_b=h_b,
                elapsed_time_ratio=elapsed_time_ratio,
                current_best_score=current_best_score,
            )
            for candidate in candidates
        ]

    def encode_candidate(
        self,
        candidate: CandidateAction,
        graph: TDGraph,
        query: IntervalCPOQuery,
        frontier_state: SharedFrontierState | None = None,
        *,
        h_f: dict[Any, float] | None = None,
        h_b: dict[Any, float] | None = None,
        elapsed_time_ratio: float = 0.0,
        current_best_score: float = 0.0,
    ) -> list[float]:
        """Encode one candidate."""
        label = candidate.label
        if label is None:
            values = [
                1.0 if candidate.direction == Direction.FORWARD else 0.0,
                0.0,
                _safe(graph.out_degree(candidate.current_node_id)),
                _safe(graph.in_degree(candidate.current_node_id)),
            ]
            return _pad(values, self.feature_dim)

        pair = label.path_function_pair
        budget = max(float(query.budget), 1e-9)
        half_budget = budget / 2.0
        hf = _finite_or_zero((h_f or {}).get(label.current_node_id, 0.0))
        hb = _finite_or_zero((h_b or {}).get(label.current_node_id, 0.0))
        interval_width = max(0.0, pair.domain_end - pair.domain_start)
        arrival_durations = [value - time for time, value in pair.arrival_function.get_breakpoints()]
        consumed_min = min(arrival_durations) if arrival_durations else 0.0
        consumed_max = max(arrival_durations) if arrival_durations else 0.0
        remaining_half_budget = max(0.0, half_budget - consumed_min)
        total_slack = max(0.0, budget - consumed_min - (hf if label.direction == Direction.FORWARD else hb))
        opposite = 0.0
        if frontier_state is not None:
            if label.direction == Direction.FORWARD:
                opposite = 1.0 if frontier_state.get_backward_labels(label.current_node_id) else 0.0
            else:
                opposite = 1.0 if frontier_state.get_forward_labels(label.current_node_id) else 0.0

        distance_feature = _coordinate_distance_feature(graph, label.current_node_id, query, label.direction)

        values = [
            1.0 if label.direction == Direction.FORWARD else 0.0,
            label.depth / 100.0,
            graph.out_degree(label.current_node_id) / 100.0,
            graph.in_degree(label.current_node_id) / 100.0,
            remaining_half_budget / budget,
            total_slack / budget,
            hf / budget,
            hb / budget,
            interval_width / max(1.0, query.t_dep_end - query.t_dep_start),
            len(pair.arrival_function.get_breakpoints()) / 100.0,
            len(pair.score_function.get_breakpoints()) / 100.0,
            float((pair.metadata or {}).get("merge_max_delta", 0.0)) / budget,
            pair.score_function.mean_value() / 100.0,
            pair.score_function.max_value() / 100.0,
            consumed_min / budget,
            consumed_max / budget,
            distance_feature,
            opposite,
            min(max(elapsed_time_ratio, 0.0), 1.0),
            current_best_score / 100.0,
            budget / 1000.0,
            float(query.score_density or 0.0),
            1.0 if label.extra_edge_used else 0.0,
            label.path_function_pair.domain_start / 1440.0,
            label.path_function_pair.domain_end / 1440.0,
        ]
        return [_finite_or_zero(value) for value in values[: self.feature_dim]]


def _coordinate_distance_feature(
    graph: TDGraph,
    node_id: Any,
    query: IntervalCPOQuery,
    direction: Direction,
) -> float:
    try:
        node = graph.get_node(node_id)
        target_id = query.destination_id if direction == Direction.FORWARD else query.source_id
        target = graph.get_node(target_id)
        if node.latitude is None or node.longitude is None or target.latitude is None or target.longitude is None:
            return 0.0
        distance = math.hypot(node.latitude - target.latitude, node.longitude - target.longitude)
        return min(distance / 1_000_000.0, 1e6)
    except Exception:
        return 0.0


def _finite_or_zero(value: float) -> float:
    try:
        value = float(value)
    except Exception:
        return 0.0
    if math.isnan(value) or math.isinf(value):
        return 0.0
    return value


def _safe(value: float) -> float:
    return _finite_or_zero(value)


def _pad(values: list[float], length: int) -> list[float]:
    values = [_finite_or_zero(value) for value in values]
    if len(values) >= length:
        return values[:length]
    return values + [0.0] * (length - len(values))
