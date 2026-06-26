"""Deterministic forward and backward label expansion engines."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ril_biscope.core.direction import Direction
from ril_biscope.core.label import Label, LabelIdGenerator
from ril_biscope.functions.merge import MergeBreakpointOptimizer
from ril_biscope.functions.split import SplitFunctionOptimizer
from ril_biscope.graph.model import TDGraph
from ril_biscope.query.interval_cpo_query import IntervalCPOQuery
from ril_biscope.search.feasibility import FeasibilityChecker, PruneReason


@dataclass(slots=True)
class ExpansionStats:
    """Structured statistics for a single expansion call."""

    generated_count: int = 0
    accepted_count: int = 0
    pruned_count_by_reason: dict[str, int] = field(default_factory=dict)
    removed_breakpoints: int = 0
    merge_max_delta: float = 0.0

    def record_prune(self, reason: PruneReason) -> None:
        """Record a prune reason."""
        key = reason.value
        self.pruned_count_by_reason[key] = self.pruned_count_by_reason.get(key, 0) + 1


@dataclass(slots=True)
class ForwardExpansionEngine:
    """Deterministic forward expansion over outgoing edges."""

    graph: TDGraph
    query: IntervalCPOQuery
    feasibility_checker: FeasibilityChecker
    split_optimizer: SplitFunctionOptimizer
    merge_optimizer: MergeBreakpointOptimizer | None = None
    h_f: dict[Any, float] | None = None
    label_id_generator: LabelIdGenerator = field(default_factory=LabelIdGenerator)

    def expand(self, label: Label) -> tuple[list[Label], ExpansionStats]:
        """Expand a forward label and return accepted children."""
        stats = ExpansionStats()
        accepted: list[Label] = []

        for edge in self.graph.outgoing_edges(label.current_node_id):
            stats.generated_count += 1
            if label.contains_node(edge.target_id):
                stats.record_prune(PruneReason.LOOP)
                continue

            try:
                extended_pair = label.path_function_pair.extend_with_edge(edge)
            except Exception:
                stats.record_prune(PruneReason.INVALID_FUNCTION)
                continue

            remaining = (self.h_f or {}).get(edge.target_id, 0.0)
            segments = self.split_optimizer.split(
                extended_pair,
                edge.target_id,
                float(self.query.budget),
                remaining,
                (self.query.t_dep_start, self.query.t_dep_end),
            )
            if not segments:
                stats.record_prune(PruneReason.EMPTY_INTERVAL)
                continue

            for segment in segments:
                merge_delta = 0.0
                removed = 0
                if self.merge_optimizer is not None:
                    merge_result = self.merge_optimizer.compress(segment)
                    segment = merge_result.path_pair
                    removed = merge_result.removed_breakpoints
                    merge_delta = merge_result.max_delta
                    stats.removed_breakpoints += removed
                    stats.merge_max_delta = max(stats.merge_max_delta, merge_delta)

                provisional = label.extend_trace(
                    edge.target_id,
                    label_id=self.label_id_generator.next(),
                    path_function_pair=segment,
                    extra_edge_used=label.extra_edge_used,
                    metadata={"edge_id": edge.edge_id, "removed_breakpoints": removed, "merge_delta": merge_delta},
                )
                check = self.feasibility_checker.check_forward(provisional, self.query, remaining)
                if not check.feasible:
                    stats.record_prune(check.prune_reason)
                    continue

                final_extra = label.extra_edge_used or check.allow_one_extra_edge
                child = provisional if final_extra == provisional.extra_edge_used else label.extend_trace(
                    edge.target_id,
                    label_id=provisional.label_id,
                    path_function_pair=segment,
                    extra_edge_used=final_extra,
                    metadata={
                        "edge_id": edge.edge_id,
                        "removed_breakpoints": removed,
                        "merge_delta": merge_delta,
                        "one_edge_overlap_used": check.allow_one_extra_edge,
                    },
                )
                accepted.append(child)
                stats.accepted_count += 1

        return accepted, stats


@dataclass(slots=True)
class BackwardExpansionEngine:
    """Deterministic backward expansion over incoming edges."""

    graph: TDGraph
    query: IntervalCPOQuery
    feasibility_checker: FeasibilityChecker
    split_optimizer: SplitFunctionOptimizer
    merge_optimizer: MergeBreakpointOptimizer | None = None
    h_b: dict[Any, float] | None = None
    label_id_generator: LabelIdGenerator = field(default_factory=lambda: LabelIdGenerator(prefix="B"))

    def expand(self, label: Label) -> tuple[list[Label], ExpansionStats]:
        """Expand a backward label and return accepted children."""
        if label.direction != Direction.BACKWARD:
            raise ValueError("BackwardExpansionEngine requires a BACKWARD label")
        stats = ExpansionStats()
        accepted: list[Label] = []

        for edge in self.graph.incoming_edges(label.current_node_id):
            stats.generated_count += 1
            if label.contains_node(edge.source_id):
                stats.record_prune(PruneReason.LOOP)
                continue

            try:
                extended_pair = label.path_function_pair.prepend_edge(edge)
            except Exception:
                stats.record_prune(PruneReason.INVALID_FUNCTION)
                continue

            remaining = (self.h_b or {}).get(edge.source_id, 0.0)
            segments = self.split_optimizer.split(
                extended_pair,
                edge.source_id,
                float(self.query.budget),
                remaining,
                (self.query.t_dep_start, self.query.t_dep_end),
            )
            if not segments:
                stats.record_prune(PruneReason.EMPTY_INTERVAL)
                continue

            for segment in segments:
                merge_delta = 0.0
                removed = 0
                if self.merge_optimizer is not None:
                    merge_result = self.merge_optimizer.compress(segment)
                    segment = merge_result.path_pair
                    removed = merge_result.removed_breakpoints
                    merge_delta = merge_result.max_delta
                    stats.removed_breakpoints += removed
                    stats.merge_max_delta = max(stats.merge_max_delta, merge_delta)

                provisional = label.extend_trace(
                    edge.source_id,
                    label_id=self.label_id_generator.next(),
                    path_function_pair=segment,
                    extra_edge_used=label.extra_edge_used,
                    metadata={"edge_id": edge.edge_id, "removed_breakpoints": removed, "merge_delta": merge_delta},
                )
                check = self.feasibility_checker.check_backward(provisional, self.query, remaining)
                if not check.feasible:
                    stats.record_prune(check.prune_reason)
                    continue

                final_extra = label.extra_edge_used or check.allow_one_extra_edge
                child = provisional if final_extra == provisional.extra_edge_used else label.extend_trace(
                    edge.source_id,
                    label_id=provisional.label_id,
                    path_function_pair=segment,
                    extra_edge_used=final_extra,
                    metadata={
                        "edge_id": edge.edge_id,
                        "removed_breakpoints": removed,
                        "merge_delta": merge_delta,
                        "one_edge_overlap_used": check.allow_one_extra_edge,
                    },
                )
                accepted.append(child)
                stats.accepted_count += 1

        return accepted, stats
