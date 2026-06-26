"""RL-guided BiSCOPE runner with deterministic safety guardrails."""

from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any

from ril_biscope.core.direction import Direction
from ril_biscope.core.label import Label, LabelIdGenerator
from ril_biscope.functions.merge import MergeBreakpointOptimizer
from ril_biscope.functions.path_function_pair import PathFunctionPair
from ril_biscope.functions.split import SplitFunctionOptimizer
from ril_biscope.graph.lower_bound import LowerBoundGraph, LowerBoundGraphBuilder
from ril_biscope.graph.model import TDGraph
from ril_biscope.query.interval_cpo_query import IntervalCPOQuery
from ril_biscope.rl.action_space import CandidateAction, RLActionSpace
from ril_biscope.rl.mask import SafeActionMask
from ril_biscope.rl.policies import HeuristicPolicy, Policy
from ril_biscope.rl.state_encoder import RLStateEncoder
from ril_biscope.search.deterministic import BiSCOPEConfig, DeterministicBiSCOPE
from ril_biscope.search.dijkstra import (
    compute_backward_heuristic_from_source,
    compute_forward_heuristic_to_destination,
)
from ril_biscope.search.expansion import BackwardExpansionEngine, ForwardExpansionEngine
from ril_biscope.search.feasibility import FeasibilityChecker
from ril_biscope.search.frontier import SharedFrontierState
from ril_biscope.search.metrics import SearchMetrics
from ril_biscope.search.path_retrieval import BiSCOPEResult, PathRetrievalEngine


@dataclass(slots=True)
class RILBiSCOPEConfig(BiSCOPEConfig):
    """Configuration for RL-guided scheduling and fallback behavior."""

    fallback_enabled: bool = True
    fallback_patience: int = 100
    runtime_fallback_ratio: float = 0.95


class RILBiSCOPERunner:
    """RL changes expansion order only; deterministic code preserves safety."""

    def __init__(
        self,
        graph: TDGraph,
        policy: Policy | None = None,
        *,
        lower_bound_graph: LowerBoundGraph | None = None,
        config: RILBiSCOPEConfig | None = None,
    ) -> None:
        self.graph = graph
        self.policy = policy or HeuristicPolicy()
        self.lower_bound_graph = lower_bound_graph or LowerBoundGraphBuilder().build(graph)
        self.config = config or RILBiSCOPEConfig()

    def run(self, query: IntervalCPOQuery) -> BiSCOPEResult:
        """Run RL-guided safe label scheduling."""
        start_time = time.perf_counter()
        metrics = SearchMetrics()
        frontier_state, frontier_labels, engines, heuristics = self._initialize(query)
        h_f, h_b = heuristics
        best_score = float("-inf")
        steps_since_improvement = 0
        used_fallback = False
        fallback_reason: str | None = None

        while (
            time.perf_counter() - start_time < query.runtime_cap_seconds
            and metrics.expanded_labels < self.config.max_expansions
            and frontier_labels
        ):
            elapsed_ratio = (time.perf_counter() - start_time) / query.runtime_cap_seconds
            if self.config.fallback_enabled and elapsed_ratio >= self.config.runtime_fallback_ratio:
                used_fallback = True
                fallback_reason = "runtime_nearly_exhausted"
                break
            if (
                self.config.fallback_enabled
                and self.config.fallback_patience > 0
                and steps_since_improvement >= self.config.fallback_patience
            ):
                used_fallback = True
                fallback_reason = "no_score_improvement"
                break

            candidates = _labels_to_actions(frontier_labels)
            action_space = RLActionSpace(candidates)
            mask = SafeActionMask.from_candidates(candidates, [True] * len(candidates))
            if not mask.valid_action_ids:
                used_fallback = True
                fallback_reason = "all_actions_masked"
                break

            try:
                states = RLStateEncoder().encode_batch(
                    candidates,
                    self.graph,
                    query,
                    frontier_state,
                    h_f=h_f,
                    h_b=h_b,
                    elapsed_time_ratio=elapsed_ratio,
                    current_best_score=max(best_score, 0.0),
                )
                action_id = self.policy.select_action(states, mask.mask, candidates)
                mask.assert_valid(action_id)
                action = action_space.get(action_id)
            except Exception:
                metrics.invalid_action_attempts += 1
                used_fallback = True
                fallback_reason = "policy_exception_or_invalid_action"
                break

            label = action.label
            frontier_labels.remove(label)
            if label.direction == Direction.FORWARD:
                children, stats = engines[0].expand(label)
                for child in children:
                    frontier_state.add_forward_label(child.current_node_id, child)
                    frontier_labels.append(child)
            else:
                children, stats = engines[1].expand(label)
                for child in children:
                    frontier_state.add_backward_label(child.current_node_id, child)
                    frontier_labels.append(child)

            metrics.expanded_labels += 1
            metrics.record_expansion(stats)

            if frontier_state.get_intersection_nodes():
                result = PathRetrievalEngine().retrieve(frontier_state, query, metrics)
                if result.feasible and result.score > best_score:
                    best_score = result.score
                    steps_since_improvement = 0
                    metrics.record_best_score(best_score, start_time)
                else:
                    steps_since_improvement += 1
            else:
                steps_since_improvement += 1

        if used_fallback and self.config.fallback_enabled:
            deterministic = DeterministicBiSCOPE(
                self.graph,
                lower_bound_graph=self.lower_bound_graph,
                config=BiSCOPEConfig(
                    max_expansions=max(1, self.config.max_expansions - metrics.expanded_labels),
                    enable_split=self.config.enable_split,
                    enable_merge=self.config.enable_merge,
                    merge_radius=self.config.merge_radius,
                    max_allowed_merge_delta=self.config.max_allowed_merge_delta,
                    seed=self.config.seed,
                ),
            )
            result = deterministic.run(query)
            result.used_fallback = True
            result.fallback_reason = fallback_reason
            result.metrics["rl_guided_prefix"] = metrics.to_dict()
            return result

        metrics.runtime = time.perf_counter() - start_time
        metrics.forward_labels = frontier_state.forward_size()
        metrics.backward_labels = frontier_state.backward_size()
        metrics.intersection_count = len(frontier_state.get_intersection_nodes())
        metrics.used_fallback = used_fallback
        metrics.fallback_reason = fallback_reason

        result = PathRetrievalEngine().retrieve(frontier_state, query, metrics)
        result.runtime = metrics.runtime
        result.metrics = metrics.to_dict()
        result.used_fallback = used_fallback
        result.fallback_reason = fallback_reason
        return result

    def _initialize(
        self,
        query: IntervalCPOQuery,
    ) -> tuple[SharedFrontierState, list[Label], tuple[ForwardExpansionEngine, BackwardExpansionEngine], tuple[dict[Any, float], dict[Any, float]]]:
        h_f = compute_forward_heuristic_to_destination(self.lower_bound_graph, query.destination_id)
        h_b = compute_backward_heuristic_from_source(self.lower_bound_graph, query.source_id)

        frontier_state = SharedFrontierState()
        forward_ids = LabelIdGenerator("RF")
        backward_ids = LabelIdGenerator("RB")
        source_label = Label.initial(
            label_id=forward_ids.next(),
            node_id=query.source_id,
            direction=Direction.FORWARD,
            path_function_pair=PathFunctionPair.initial(query.t_dep_start, query.t_dep_end),
        )
        destination_label = Label.initial(
            label_id=backward_ids.next(),
            node_id=query.destination_id,
            direction=Direction.BACKWARD,
            path_function_pair=PathFunctionPair.initial(query.t_dep_start, query.t_dep_end),
        )
        frontier_state.add_forward_label(query.source_id, source_label)
        frontier_state.add_backward_label(query.destination_id, destination_label)

        checker = FeasibilityChecker()
        splitter = SplitFunctionOptimizer(enabled=self.config.enable_split)
        merger = MergeBreakpointOptimizer(
            merge_radius=self.config.merge_radius,
            max_allowed_delta=self.config.max_allowed_merge_delta,
            seed=query.seed if query.seed is not None else self.config.seed,
            enabled=self.config.enable_merge,
        )

        engines = (
            ForwardExpansionEngine(self.graph, query, checker, splitter, merger, h_f, label_id_generator=forward_ids),
            BackwardExpansionEngine(self.graph, query, checker, splitter, merger, h_b, label_id_generator=backward_ids),
        )
        return frontier_state, [source_label, destination_label], engines, (h_f, h_b)


def _labels_to_actions(labels: list[Label]) -> list[CandidateAction]:
    return [
        CandidateAction(
            action_id=index,
            label_id=label.label_id,
            direction=label.direction,
            current_node_id=label.current_node_id,
            candidate_index=index,
            label=label,
        )
        for index, label in enumerate(labels)
    ]
