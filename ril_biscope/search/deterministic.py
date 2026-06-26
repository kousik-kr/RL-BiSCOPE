"""Single-thread deterministic BiSCOPE runner."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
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
class BiSCOPEConfig:
    """Configuration for deterministic BiSCOPE."""

    max_expansions: int = 5000
    enable_split: bool = True
    enable_merge: bool = False
    merge_radius: float = 0.0
    max_allowed_merge_delta: float | None = None
    alternate_directions: bool = True
    seed: int | None = None


class DeterministicBiSCOPE:
    """Correctness baseline with no RL policy logic."""

    def __init__(
        self,
        graph: TDGraph,
        *,
        lower_bound_graph: LowerBoundGraph | None = None,
        config: BiSCOPEConfig | None = None,
    ) -> None:
        self.graph = graph
        self.lower_bound_graph = lower_bound_graph or LowerBoundGraphBuilder().build(graph)
        self.config = config or BiSCOPEConfig()

    def run(self, query: IntervalCPOQuery) -> BiSCOPEResult:
        """Run deterministic bidirectional label expansion."""
        start_time = time.perf_counter()
        metrics = SearchMetrics()
        h_f = compute_forward_heuristic_to_destination(self.lower_bound_graph, query.destination_id)
        h_b = compute_backward_heuristic_from_source(self.lower_bound_graph, query.source_id)

        frontier_state = SharedFrontierState()
        source_pair = PathFunctionPair.initial(query.t_dep_start, query.t_dep_end)
        destination_pair = PathFunctionPair.initial(query.t_dep_start, query.t_dep_end)

        forward_ids = LabelIdGenerator("F")
        backward_ids = LabelIdGenerator("B")
        source_label = Label.initial(
            label_id=forward_ids.next(),
            node_id=query.source_id,
            direction=Direction.FORWARD,
            path_function_pair=source_pair,
        )
        destination_label = Label.initial(
            label_id=backward_ids.next(),
            node_id=query.destination_id,
            direction=Direction.BACKWARD,
            path_function_pair=destination_pair,
        )

        frontier_state.add_forward_label(query.source_id, source_label)
        frontier_state.add_backward_label(query.destination_id, destination_label)
        forward_queue: deque[Label] = deque([source_label])
        backward_queue: deque[Label] = deque([destination_label])

        checker = FeasibilityChecker()
        splitter = SplitFunctionOptimizer(enabled=self.config.enable_split)
        merger = MergeBreakpointOptimizer(
            merge_radius=self.config.merge_radius,
            max_allowed_delta=self.config.max_allowed_merge_delta,
            seed=query.seed if query.seed is not None else self.config.seed,
            enabled=self.config.enable_merge,
        )
        forward_engine = ForwardExpansionEngine(
            self.graph,
            query,
            checker,
            splitter,
            merger,
            h_f,
            label_id_generator=forward_ids,
        )
        backward_engine = BackwardExpansionEngine(
            self.graph,
            query,
            checker,
            splitter,
            merger,
            h_b,
            label_id_generator=backward_ids,
        )

        turn = 0
        while (
            time.perf_counter() - start_time < query.runtime_cap_seconds
            and metrics.expanded_labels < self.config.max_expansions
            and (forward_queue or backward_queue)
        ):
            expand_forward = self._choose_direction(forward_queue, backward_queue, turn)
            if expand_forward:
                label = forward_queue.popleft()
                children, stats = forward_engine.expand(label)
                metrics.expanded_labels += 1
                metrics.record_expansion(stats)
                for child in children:
                    frontier_state.add_forward_label(child.current_node_id, child)
                    forward_queue.append(child)
            else:
                label = backward_queue.popleft()
                children, stats = backward_engine.expand(label)
                metrics.expanded_labels += 1
                metrics.record_expansion(stats)
                for child in children:
                    frontier_state.add_backward_label(child.current_node_id, child)
                    backward_queue.append(child)
            turn += 1

        metrics.runtime = time.perf_counter() - start_time
        metrics.forward_labels = frontier_state.forward_size()
        metrics.backward_labels = frontier_state.backward_size()
        metrics.intersection_count = len(frontier_state.get_intersection_nodes())

        result = PathRetrievalEngine().retrieve(frontier_state, query, metrics)
        result.runtime = metrics.runtime
        result.metrics = metrics.to_dict()
        if result.feasible:
            metrics.record_best_score(result.score, start_time)
            result.metrics = metrics.to_dict()
        return result

    def _choose_direction(self, forward_queue: deque[Label], backward_queue: deque[Label], turn: int) -> bool:
        if not backward_queue:
            return True
        if not forward_queue:
            return False
        if self.config.alternate_directions:
            return turn % 2 == 0
        return len(forward_queue) <= len(backward_queue)
