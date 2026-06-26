"""RL environment wrapper around deterministic BiSCOPE components."""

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
from ril_biscope.rl.reward import RewardFunction
from ril_biscope.rl.state_encoder import RLStateEncoder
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
class EnvObservation:
    """Observation returned by `RILBiSCOPEEnv.observe`."""

    states: list[list[float]]
    mask: list[bool]
    candidates: list[CandidateAction]


class RILBiSCOPEEnv:
    """Step-by-step safe expansion-scheduling environment."""

    def __init__(
        self,
        graph: TDGraph,
        *,
        lower_bound_graph: LowerBoundGraph | None = None,
        max_steps: int = 1000,
        seed: int | None = None,
    ) -> None:
        self.graph = graph
        self.lower_bound_graph = lower_bound_graph or LowerBoundGraphBuilder().build(graph)
        self.max_steps = max_steps
        self.seed = seed
        self.query: IntervalCPOQuery | None = None
        self.frontier_state = SharedFrontierState()
        self.frontier_labels: list[Label] = []
        self.metrics = SearchMetrics()
        self._done = True
        self._start_time = 0.0
        self._best_result = BiSCOPEResult()
        self._best_score = 0.0
        self._h_f: dict[Any, float] = {}
        self._h_b: dict[Any, float] = {}
        self._forward_engine: ForwardExpansionEngine | None = None
        self._backward_engine: BackwardExpansionEngine | None = None
        self._reward = RewardFunction()

    def reset(self, query: IntervalCPOQuery) -> EnvObservation:
        """Reset the environment for a query."""
        self.query = query
        self.frontier_state = SharedFrontierState()
        self.frontier_labels = []
        self.metrics = SearchMetrics()
        self._done = False
        self._start_time = time.perf_counter()
        self._best_result = BiSCOPEResult()
        self._best_score = 0.0
        self._h_f = compute_forward_heuristic_to_destination(self.lower_bound_graph, query.destination_id)
        self._h_b = compute_backward_heuristic_from_source(self.lower_bound_graph, query.source_id)

        forward_ids = LabelIdGenerator("EF")
        backward_ids = LabelIdGenerator("EB")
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
        self.frontier_state.add_forward_label(query.source_id, source_label)
        self.frontier_state.add_backward_label(query.destination_id, destination_label)
        self.frontier_labels.extend([source_label, destination_label])

        checker = FeasibilityChecker()
        splitter = SplitFunctionOptimizer()
        merger = MergeBreakpointOptimizer(enabled=False)
        self._forward_engine = ForwardExpansionEngine(self.graph, query, checker, splitter, merger, self._h_f, label_id_generator=forward_ids)
        self._backward_engine = BackwardExpansionEngine(self.graph, query, checker, splitter, merger, self._h_b, label_id_generator=backward_ids)
        return self.observe()

    def observe(self) -> EnvObservation:
        """Return current candidate features and safe mask."""
        self._require_query()
        candidates = _labels_to_actions(self.frontier_labels)
        mask = SafeActionMask.from_candidates(candidates, [True] * len(candidates)).mask
        states = RLStateEncoder().encode_batch(
            candidates,
            self.graph,
            self.query,
            self.frontier_state,
            h_f=self._h_f,
            h_b=self._h_b,
            elapsed_time_ratio=self._elapsed_ratio(),
            current_best_score=self._best_score,
        )
        return EnvObservation(states, list(mask), candidates)

    def step(self, action_id: int) -> tuple[EnvObservation, float, bool, dict[str, Any]]:
        """Expand the selected safe candidate."""
        query = self._require_query()
        if self._done:
            return self.observe(), 0.0, True, {"done_reason": "already_done"}

        observation = self.observe()
        mask = SafeActionMask.from_candidates(observation.candidates, observation.mask)
        mask.assert_valid(action_id)
        action = RLActionSpace(observation.candidates).get(action_id)
        if action.label is None or action.label not in self.frontier_labels:
            raise ValueError("selected action label is no longer in the frontier")

        previous_best = self._best_score
        label = action.label
        self.frontier_labels.remove(label)

        if label.direction == Direction.FORWARD:
            assert self._forward_engine is not None
            children, stats = self._forward_engine.expand(label)
            for child in children:
                self.frontier_state.add_forward_label(child.current_node_id, child)
                self.frontier_labels.append(child)
        else:
            assert self._backward_engine is not None
            children, stats = self._backward_engine.expand(label)
            for child in children:
                self.frontier_state.add_backward_label(child.current_node_id, child)
                self.frontier_labels.append(child)

        self.metrics.expanded_labels += 1
        self.metrics.record_expansion(stats)
        if self.frontier_state.get_intersection_nodes():
            result = PathRetrievalEngine().retrieve(self.frontier_state, query, self.metrics)
            if result.feasible and result.score >= self._best_score:
                self._best_result = result
                self._best_score = result.score

        terminal = self._should_finish()
        self._done = terminal
        reward = self._reward.compute(
            previous_best_score=previous_best,
            new_best_score=self._best_score,
            expansion_cost=1.0,
            runtime_elapsed=time.perf_counter() - self._start_time,
            number_of_breakpoints_processed=stats.removed_breakpoints,
            terminal=terminal,
            final_feasibility=self._best_result.feasible,
        )
        return self.observe(), reward, terminal, {"best_score": self._best_score}

    def done(self) -> bool:
        """Return environment terminal status."""
        return self._done

    def get_best_result(self) -> BiSCOPEResult:
        """Return best feasible result found so far."""
        self.metrics.runtime = time.perf_counter() - self._start_time if self._start_time else 0.0
        self._best_result.runtime = self.metrics.runtime
        self._best_result.metrics = self.metrics.to_dict()
        return self._best_result

    def _should_finish(self) -> bool:
        query = self._require_query()
        return (
            self.metrics.expanded_labels >= self.max_steps
            or not self.frontier_labels
            or time.perf_counter() - self._start_time >= query.runtime_cap_seconds
        )

    def _elapsed_ratio(self) -> float:
        if self.query is None or self.query.runtime_cap_seconds <= 0:
            return 0.0
        return min(1.0, (time.perf_counter() - self._start_time) / self.query.runtime_cap_seconds)

    def _require_query(self) -> IntervalCPOQuery:
        if self.query is None:
            raise RuntimeError("environment must be reset with a query before use")
        return self.query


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
